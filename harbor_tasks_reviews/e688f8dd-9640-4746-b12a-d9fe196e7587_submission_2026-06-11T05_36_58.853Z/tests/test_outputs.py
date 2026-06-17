"""
Verifier tests for csharp-jws-key-rotation-audit-cli.

Runs jws-ingest and jws-export, validates SQLite state and rotation audit JSON
against jws_expect (signing scope, kid rotation, grace, nonce reuse, audit_hash).
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path

from gen_jws_fixtures import (
    bad_crc_lines,
    demo_lines,
    duplicate_seq_lines,
    export_order_trap_lines,
    grace_boundary_lines,
    grace_past_boundary_lines,
    kid_lex_trap_lines,
    kid_supersede_lines,
    mid_batch_bad_crc_lines,
    mixed_batch_lines,
    mixed_tenant_lines,
    nonce_reuse_batch2_lines,
    out_of_order_lines,
    preseed_bootstrap_lines,
    preseed_sign_only_lines,
    write_jsonl,
)
from jws_expect import (
    build_demo_expect,
    build_export_order_expect,
    build_grace_expect,
    build_grace_past_expect,
    build_kid_supersede_expect,
    build_kid_trap_expect,
    build_nonce_reuse_expect,
    build_out_of_order_expect,
    build_preseed_nonce_expect,
)

INGEST = Path("/app/bin/jws-ingest")
EXPORT = Path("/app/bin/jws-export")
PUBLIC = Path("/app/fixtures/public/sample_events.jsonl")


def run_ingest(db: Path, events: Path) -> subprocess.CompletedProcess[str]:
    db.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [
            str(INGEST),
            "--db",
            str(db),
            "--events",
            str(events),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )


def run_export(db: Path, tenant_id: str, out: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            str(EXPORT),
            "--db",
            str(db),
            "--tenant-id",
            tenant_id,
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )


def connect(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    return conn


def table_row_count(db: Path, table: str) -> int:
    """Return row count for table; 0 when ingest failed before migrations ran."""
    if not db.is_file():
        return 0
    conn = connect(db)
    try:
        return conn.execute(f"SELECT COUNT(*) c FROM {table}").fetchone()["c"]
    except sqlite3.OperationalError:
        return 0
    finally:
        conn.close()


def load_report(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def assert_report_matches(doc: dict, expected: dict) -> None:
    assert doc["tenant_id"] == expected["tenant_id"]
    assert doc["keys"] == expected["keys"]
    assert doc["signatures"] == expected["signatures"]
    assert doc["stats"] == expected["stats"]
    assert doc["audit_hash"] == expected["audit_hash"]


def test_public_demo_ingest_export(tmp_path: Path) -> None:
    """Contract BR-001, BR-014: public sample ingests and exports rotation audit JSON with audit_hash."""
    db = tmp_path / "demo.db"
    out = tmp_path / "demo.json"
    expected = build_demo_expect()

    proc = run_ingest(db, PUBLIC)
    assert proc.returncode == 0, proc.stderr + proc.stdout

    proc2 = run_export(db, "TEN-DEMO", out)
    assert proc2.returncode == 0, proc2.stderr + proc2.stdout

    assert_report_matches(load_report(out), expected)
    assert connect(db).execute("SELECT COUNT(*) c FROM key_rows").fetchone()["c"] == 2
    assert connect(db).execute("SELECT COUNT(*) c FROM sign_rows").fetchone()["c"] == 2


def test_idempotent_file_replay(tmp_path: Path) -> None:
    """Contract BR-002: re-ingesting identical file bytes is idempotent."""
    db = tmp_path / "idem.db"
    assert run_ingest(db, PUBLIC).returncode == 0
    n_keys = connect(db).execute("SELECT COUNT(*) c FROM key_rows").fetchone()["c"]
    n_signs = connect(db).execute("SELECT COUNT(*) c FROM sign_rows").fetchone()["c"]
    assert run_ingest(db, PUBLIC).returncode == 0
    assert connect(db).execute("SELECT COUNT(*) c FROM key_rows").fetchone()["c"] == n_keys
    assert connect(db).execute("SELECT COUNT(*) c FROM sign_rows").fetchone()["c"] == n_signs


def test_kid_rotation_effective_not_lex(tmp_path: Path) -> None:
    """Contract BR-003: active kid uses greatest effective_at_sec, not lexicographic kid."""
    db = tmp_path / "kid.db"
    path = tmp_path / "kid.jsonl"
    write_jsonl(path, kid_lex_trap_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "kid-out.json"
    assert run_export(db, "TEN-KID", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_kid_trap_expect())
    assert doc["signatures"][0]["kid_active_correct"] is True


def test_expiry_grace_past_boundary(tmp_path: Path) -> None:
    """Contract BR-005: issued_at_sec past not_after_sec + expiry_grace_sec is not within_cert_grace."""
    db = tmp_path / "gracepast.db"
    path = tmp_path / "gracepast.jsonl"
    write_jsonl(path, grace_past_boundary_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "gracepast-out.json"
    assert run_export(db, "TEN-GRACEPAST", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_grace_past_expect())
    assert doc["signatures"][0]["within_cert_grace"] is False


def test_ingest_mid_batch_crc_rollback(tmp_path: Path) -> None:
    """Contract BR-008: valid KEY_PUBLISH then bad line_crc rolls back with zero persisted rows."""
    db = tmp_path / "mid.db"
    path = tmp_path / "mid.jsonl"
    write_jsonl(path, mid_batch_bad_crc_lines())
    proc = run_ingest(db, path)
    assert proc.returncode != 0
    assert table_row_count(db, "key_rows") == 0
    assert table_row_count(db, "sign_rows") == 0


def test_signing_input_scope_two_part(tmp_path: Path) -> None:
    """Contract BR-013: signing_input_scope_ok reflects RFC 7515 two-part scope, not three-part JWS."""
    db = tmp_path / "scope.db"
    out = tmp_path / "scope-out.json"
    assert run_ingest(db, PUBLIC).returncode == 0
    assert run_export(db, "TEN-DEMO", out).returncode == 0
    doc = load_report(out)
    assert all(s["signing_input_scope_ok"] for s in doc["signatures"])
    assert_report_matches(doc, build_demo_expect())


def test_rebuild_script_produces_runnable_clis(tmp_path: Path) -> None:
    """Contract BR-015: rebuild.sh publishes both CLIs and public demo still runs after rebuild."""
    proc = subprocess.run(
        ["bash", "/app/scripts/rebuild.sh"],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    db = tmp_path / "rebuild.db"
    out = tmp_path / "rebuild-out.json"
    assert run_ingest(db, PUBLIC).returncode == 0
    assert run_export(db, "TEN-DEMO", out).returncode == 0
    assert_report_matches(load_report(out), build_demo_expect())


def test_expiry_grace_boundary(tmp_path: Path) -> None:
    """Contract BR-004: signatures inside expiry_grace_sec after not_after_sec stay within_cert_grace."""
    db = tmp_path / "grace.db"
    path = tmp_path / "grace.jsonl"
    write_jsonl(path, grace_boundary_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "grace-out.json"
    assert run_export(db, "TEN-GRACE", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_grace_expect())
    assert doc["signatures"][0]["within_cert_grace"] is True


def test_out_of_order_jsonl_sorted_by_event_seq(tmp_path: Path) -> None:
    """Contract BR-006: replay sorts by event_seq, not physical file order."""
    db = tmp_path / "oo.db"
    path = tmp_path / "oo.jsonl"
    write_jsonl(path, out_of_order_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "oo-out.json"
    assert run_export(db, "TEN-OO", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_out_of_order_expect())
    assert doc["signatures"][0]["kid_active_correct"] is True


def test_nonce_reuse_across_batches(tmp_path: Path) -> None:
    """Contract BR-007: nonce reuse is detected across separate ingested files for one tenant."""
    db = tmp_path / "nonce.db"
    demo_path = tmp_path / "demo.jsonl"
    write_jsonl(demo_path, demo_lines())
    assert run_ingest(db, demo_path).returncode == 0
    batch2 = tmp_path / "batch2.jsonl"
    write_jsonl(batch2, nonce_reuse_batch2_lines())
    assert run_ingest(db, batch2).returncode == 0
    out = tmp_path / "nonce-out.json"
    assert run_export(db, "TEN-DEMO", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_nonce_reuse_expect())
    assert doc["stats"]["nonce_reuse_count"] == 1
    batch2_sign = next(s for s in doc["signatures"] if s["issued_at_sec"] == 5000)
    assert batch2_sign["nonce_reused"] is True


def test_bad_crc_fails_whole_ingest(tmp_path: Path) -> None:
    """Contract BR-008: line_crc mismatch fails ingest without persisting partial rows."""
    db = tmp_path / "bad.db"
    path = tmp_path / "bad.jsonl"
    write_jsonl(path, bad_crc_lines())
    proc = run_ingest(db, path)
    assert proc.returncode != 0
    assert table_row_count(db, "key_rows") == 0


def test_mixed_tenant_rejected(tmp_path: Path) -> None:
    """Contract BR-009: mixed tenant_id in one file is rejected."""
    db = tmp_path / "mix.db"
    path = tmp_path / "mix.jsonl"
    write_jsonl(path, mixed_tenant_lines())
    assert run_ingest(db, path).returncode != 0


def test_mixed_batch_id_rejected(tmp_path: Path) -> None:
    """Contract BR-009: mixed batch_id in one file is rejected."""
    db = tmp_path / "mixbatch.db"
    path = tmp_path / "mixbatch.jsonl"
    write_jsonl(path, mixed_batch_lines())
    proc = run_ingest(db, path)
    assert proc.returncode != 0
    assert table_row_count(db, "key_rows") == 0


def test_duplicate_event_seq_rejected(tmp_path: Path) -> None:
    """Contract BR-010: duplicate event_seq within a file rolls back the ingest."""
    db = tmp_path / "dup.db"
    path = tmp_path / "dup.jsonl"
    write_jsonl(path, duplicate_seq_lines())
    assert run_ingest(db, path).returncode != 0
    assert table_row_count(db, "key_rows") == 0


def test_kid_supersede_replaces_same_kid(tmp_path: Path) -> None:
    """Contract BR-011: same kid republish upserts not_after_sec for later signatures."""
    db = tmp_path / "super.db"
    path = tmp_path / "super.jsonl"
    write_jsonl(path, kid_supersede_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "super-out.json"
    assert run_export(db, "TEN-SUPER", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_kid_supersede_expect())
    assert connect(db).execute("SELECT COUNT(*) c FROM key_rows").fetchone()["c"] == 1
    assert doc["signatures"][0]["within_cert_grace"] is True
    assert doc["signatures"][0]["kid_active_correct"] is True


def test_export_signatures_sorted_by_event_seq(tmp_path: Path) -> None:
    """Contract BR-012, BR-014: export signatures sorted by event_seq; audit_hash matches schema."""
    db = tmp_path / "eo.db"
    path = tmp_path / "eo.jsonl"
    write_jsonl(path, export_order_trap_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "eo-out.json"
    assert run_export(db, "TEN-EO", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_export_order_expect())
    seqs = [s["event_seq"] for s in doc["signatures"]]
    assert seqs == sorted(seqs)
    assert seqs == [2, 3]


def test_preseeded_db_nonce_detected(tmp_path: Path) -> None:
    """Contract BR-007: nonce reuse detects nonces already stored in SQLite before ingest."""
    db = tmp_path / "pre.db"
    boot = tmp_path / "pre-boot.jsonl"
    write_jsonl(boot, preseed_bootstrap_lines())
    assert run_ingest(db, boot).returncode == 0
    conn = connect(db)
    conn.execute(
        """
        INSERT INTO sign_rows (
          tenant_id, batch_id, event_seq, kid_used, protected_b64, payload_b64,
          signature_b64, nonce, issued_at_sec, signing_input_scope_ok,
          kid_active_correct, within_cert_grace, nonce_reused
        ) VALUES (
          'TEN-PRE', 'BATCH-SEED', 99, 'k-pre', 'aGVh', 'cGF5', 'c2ln',
          'n-preseed', 1500, 1, 1, 1, 0
        )
        """
    )
    conn.commit()
    conn.close()

    path = tmp_path / "pre-sign.jsonl"
    write_jsonl(path, preseed_sign_only_lines())
    assert run_ingest(db, path).returncode == 0
    out = tmp_path / "pre-out.json"
    assert run_export(db, "TEN-PRE", out).returncode == 0
    doc = load_report(out)
    assert_report_matches(doc, build_preseed_nonce_expect())
    assert doc["stats"]["nonce_reuse_count"] == 1
    reused = next(s for s in doc["signatures"] if s["event_seq"] == 1)
    assert reused["nonce_reused"] is True
