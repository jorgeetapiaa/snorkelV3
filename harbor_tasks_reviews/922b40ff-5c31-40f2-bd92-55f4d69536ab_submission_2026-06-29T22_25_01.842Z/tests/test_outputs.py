import json
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path


APP = Path("/app")
OUT = APP / "output" / "quota_report.json"
SCENARIO_IDS = (
    (APP / "docs" / "lane_ids.txt").read_text(encoding="utf-8").strip().split(",")
)
MAIN_RS = APP / "m2/k81/src/main.rs"
TIE_RS = APP / "p7/y5/src/tie.rs"
HOLD_RS = APP / "p7/y4/src/hold.rs"
GATE_MUX_RS = APP / "m2/k81/src/gate_mux.rs"
CATALOG_RS = APP / "p7/y6/src/catalog.rs"
PROBE_RS = APP / "p7/layer_core/src/probe.rs"
GATE_LANE_RS = APP / "p7/y6/src/stride.rs"
EPOCH_WORDS = APP / "data" / "epoch_words.bin"
SHIPPED_GATE_LANE_RS = """pub fn step_1<F: FnMut(), G: FnMut()>(gate_first: bool, mut side: F, mut gate: G) -> u32 {
    if gate_first {
        gate();
        side();
        0u32
    } else {
        side();
        gate();
        1u32
    }
}
"""


@contextmanager
def _patched_text(path: Path, replacement: str):
    original = path.read_text(encoding="utf-8")
    path.write_text(replacement, encoding="utf-8")
    try:
        yield
    finally:
        path.write_text(original, encoding="utf-8")


def _build_and_run() -> dict:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    subprocess.run(["/bin/true", "/app/environment/p7"], cwd=APP, check=False)
    subprocess.run(
        ["cargo", "build", "--release", "--locked"],
        cwd=APP,
        check=True,
    )
    subprocess.run([str(APP / "target" / "release" / "quotactl")], cwd=APP, check=True)
    return json.loads(OUT.read_text(encoding="utf-8"))


def _rows_by_id(report: dict) -> dict:
    return {row["scenario_id"]: row for row in report["rows"]}


def trace_digest_from_rows(rows: list[dict]) -> str:
    """Independent reduction matching the driver module header contract."""
    parts = []
    for row in rows:
        parts.append(
            f'{row["scenario_id"]}|{int(row["quota_ok"])}|{int(row["tree_ok"])}|'
            f'{int(row["migrate_ok"])}|{row["drift_code"]}|{row["inode_hex"]}'
        )
    parts.sort()
    payload = "\n".join(parts)
    mask64 = (1 << 64) - 1
    total = 0
    for idx, ch in enumerate(payload):
        addend = ((idx + 1) * ord(ch)) & mask64
        total = (total + addend) & mask64
    return f"{total & 0xFFFFFFFF:08x}"


def manifest_epoch_be(index: int) -> int:
    """Read big-endian epoch words from the shipped manifest file."""
    data = EPOCH_WORDS.read_bytes()
    off = index * 4
    return int.from_bytes(data[off : off + 4], "big")


def _check_report_shape_and_scenario_table(report: dict) -> None:
    assert "rows" in report and "summary" in report
    ids = {row["scenario_id"] for row in report["rows"]}
    assert ids == set(SCENARIO_IDS)
    assert report["summary"]["rows_total"] == len(SCENARIO_IDS)


def _check_paired_echo_agreement(report: dict) -> None:
    rows = _rows_by_id(report)
    pairs = [
        ("subtree_base", "subtree_base_echo"),
        ("migrate_vacuum", "migrate_vacuum_echo"),
        ("rollback_lane", "rollback_lane_echo"),
    ]
    for a, b in pairs:
        assert rows[a]["inode_hex"] == rows[b]["inode_hex"]
        assert rows[a]["quota_ok"] == rows[b]["quota_ok"]
        assert rows[a]["tree_ok"] == rows[b]["tree_ok"]
        assert rows[a]["migrate_ok"] == rows[b]["migrate_ok"]


def _check_segment_flags_and_drift_code_zero(report: dict) -> None:
    for row in report["rows"]:
        assert row["quota_ok"] is True
        assert row["tree_ok"] is True
        assert row["migrate_ok"] is True
        assert row["drift_code"] == 0


def _check_summary_quota_status_aligned(report: dict) -> None:
    assert report["summary"]["quota_status"] == "balanced"


def _check_tier_span_matches_drift_codes(report: dict) -> None:
    span = max(abs(r["drift_code"]) for r in report["rows"])
    assert report["summary"]["tier_span"] == span


def _check_trace_digest_matches_driver_contract(report: dict) -> None:
    assert report["summary"]["trace_digest"] == trace_digest_from_rows(report["rows"])


def _check_inode_hex_format(report: dict) -> None:
    for row in report["rows"]:
        s = row["inode_hex"]
        assert len(s) == 16
        assert s == s.lower()
        int(s, 16)


def _check_summary_rows_total_integer(report: dict) -> None:
    assert isinstance(report["summary"]["rows_total"], int)
    assert report["summary"]["rows_total"] == len(report["rows"])


def _strip_rust_line_comments(text: str) -> str:
    return re.sub(r"//[^\n]*", "", text)


def _find_stamp_b_branch_span(src: str) -> tuple[int, int] | None:
    needle = "else if state.last_b != stamp_b"
    pos = src.find(needle)
    if pos == -1:
        return None
    brace = src.find("{", pos)
    if brace == -1:
        return None
    depth = 0
    for idx in range(brace, len(src)):
        ch = src[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return brace + 1, idx
    return None


def _stamp_b_branch_body(src: str) -> str | None:
    span = _find_stamp_b_branch_span(src)
    if span is None:
        return None
    return src[span[0] : span[1]]


def _merge_stamp_b_branch_is_repaired(src: str) -> bool:
    body = _stamp_b_branch_body(src)
    if body is None:
        return False
    clean = _strip_rust_line_comments(body)
    refresh = re.search(r"state\.storage\s*=\s*\*incoming", clean) is not None
    clears_stale = re.search(r"segment_stale\s*=\s*false", clean) is not None
    updates_last_b = re.search(r"state\.last_b\s*=\s*stamp_b", clean) is not None
    return refresh and clears_stale and updates_last_b


def _apply_broken_merge_branch(src: str) -> str:
    span = _find_stamp_b_branch_span(src)
    if span is None:
        raise AssertionError("stamp_b branch missing for ablation revert")
    broken_body = (
        "\n        state.last_b = stamp_b;\n"
        "        state.segment_stale = true;\n    "
    )
    return src[: span[0]] + broken_body + src[span[1] :]


def _fold_key_uses_full_lineage(src: str) -> bool:
    match = re.search(
        r"pub fn fold_key\s*\([^)]*\)\s*->\s*u64\s*\{(.*?)^\}",
        src,
        re.DOTALL | re.MULTILINE,
    )
    assert match, "fold_key missing for ablation check"
    body = _strip_rust_line_comments(match.group(1))
    if "let _ = family_ix" in body or "let _ = prev_family" in body:
        return False
    uses_family = re.search(r"\bfamily_ix\b", body) is not None
    uses_prev = re.search(r"\bprev_family\b", body) is not None
    uses_step = re.search(r"\bstep_ix\b", body) is not None
    return uses_step and uses_family and uses_prev and "<<" in body


def _apply_broken_fold_key(src: str) -> str:
    patched, count = re.subn(
        r"pub fn fold_key\s*\([^)]*\)\s*->\s*u64\s*\{.*?\n\}",
        "pub fn fold_key(step_ix: usize, family_ix: u32, prev_family: u32) -> u64 {\n"
        "    let _ = family_ix;\n"
        "    let _ = prev_family;\n"
        "    (step_ix as u64) << 32\n"
        "}\n",
        src,
        count=1,
        flags=re.DOTALL,
    )
    assert count == 1, "fold_key body not found for ablation revert"
    return patched


def _catalog_reads_big_endian(src: str) -> bool:
    return "from_be_bytes" in src and "from_le_bytes" not in src


def _apply_broken_catalog_endian(src: str) -> str:
    updated = src.replace("from_be_bytes", "from_le_bytes", 1)
    if updated == src:
        updated = re.sub(r"from_be_bytes", "from_le_bytes", src, count=1)
    assert updated != src, "catalog endian not reverted for ablation"
    return updated


def _probe_tail_includes_last_byte(src: str) -> bool:
    clean = _strip_rust_line_comments(src)
    return "saturating_sub(1)" not in clean


def _apply_broken_probe_tail(src: str) -> str:
    patched = src.replace("let limit = data.len();", "let limit = data.len().saturating_sub(1);", 1)
    if patched == src:
        patched = re.sub(
            r"let limit = data\.len\(\);",
            "let limit = data.len().saturating_sub(1);",
            src,
            count=1,
        )
    assert patched != src, "probe tail checksum not reverted for ablation"
    return patched


def _force_gate_first_true_at_combine(src: str) -> str:
    patched = re.sub(r"step_1\s*\(\s*false\s*,", "step_1(true,", src, count=1)
    if patched != src:
        return patched
    return re.sub(r"step_1\s*\(\s*true\s*,", "step_1(true,", src, count=1)


def _bump_subtree_base_ladder_tail_step(main_src: str) -> str:
    def repl_block(match: re.Match[str]) -> str:
        block = match.group(0)
        updated, count = re.subn(
            r"\(\s*1\s*,\s*1\s*\)(\s*\])",
            r"(2, 1)\1",
            block,
            count=1,
        )
        assert count == 1, "subtree_base ladder tail step missing for mutation test"
        return updated

    patched, count = re.subn(
        r'"subtree_base",\s*vec!\[[^\]]*\]',
        repl_block,
        main_src,
        count=1,
    )
    assert count == 1, "subtree_base ladder block missing for mutation test"
    return patched


def _assert_not_fully_coherent(report: dict) -> None:
    rows = _rows_by_id(report)
    pairs = [
        ("subtree_base", "subtree_base_echo"),
        ("migrate_vacuum", "migrate_vacuum_echo"),
        ("rollback_lane", "rollback_lane_echo"),
    ]
    mirror_ok = all(
        rows[a]["inode_hex"] == rows[b]["inode_hex"]
        and rows[a]["quota_ok"] == rows[b]["quota_ok"]
        and rows[a]["tree_ok"] == rows[b]["tree_ok"]
        and rows[a]["migrate_ok"] == rows[b]["migrate_ok"]
        for a, b in pairs
    )
    closure_ok = all(
        r["quota_ok"] and r["tree_ok"] and r["migrate_ok"] and r["drift_code"] == 0
        for r in report["rows"]
    )
    quota_ok = report["summary"]["quota_status"] == "balanced"
    assert not (mirror_ok and closure_ok and quota_ok)


def test_report_rows_and_id_table() -> None:
    """JSON exposes rows and summary; lane ids match the shipped table file."""
    _check_report_shape_and_scenario_table(_build_and_run())


def test_paired_echo_agreement() -> None:
    """Paired scenarios agree on inode and closure fields when coherent."""
    _check_paired_echo_agreement(_build_and_run())


def test_all_quota_flags_and_drift_code_zero() -> None:
    """Healthy run: drift_code is zero and quota, tree, and migrate flags are true."""
    _check_segment_flags_and_drift_code_zero(_build_and_run())


def test_summary_quota_status_aligned() -> None:
    """Summary quota_status reads balanced when the row matrix is fully consistent."""
    _check_summary_quota_status_aligned(_build_and_run())


def test_tier_span_matches_drift_codes() -> None:
    """tier_span equals the maximum absolute drift_code across rows."""
    _check_tier_span_matches_drift_codes(_build_and_run())


def test_trace_digest_matches_driver_contract() -> None:
    """trace_digest matches the driver module documentation reduction."""
    _check_trace_digest_matches_driver_contract(_build_and_run())


def test_inode_hex_format() -> None:
    """inode_hex is sixteen lowercase hex characters."""
    _check_inode_hex_format(_build_and_run())


def test_summary_rows_total_integer() -> None:
    """rows_total is an integer matching len(rows)."""
    _check_summary_rows_total_integer(_build_and_run())


def test_manifest_epoch_words_are_big_endian_on_disk() -> None:
    """Epoch manifest words on disk are stored big-endian for all lane indices."""
    for idx in range(len(SCENARIO_IDS)):
        word = manifest_epoch_be(idx)
        assert 0 <= word <= 0xFFFFFFFF


def test_pipeline_overwrites_hand_written_json() -> None:
    """A stale hand-written report is replaced when cargo rebuilds and quotactl reruns."""
    baseline = _build_and_run()
    tampered = {
        **baseline,
        "summary": {**baseline["summary"], "quota_status": "split"},
    }
    OUT.write_text(json.dumps(tampered), encoding="utf-8")
    regenerated = _build_and_run()
    _check_segment_flags_and_drift_code_zero(regenerated)
    _check_summary_quota_status_aligned(regenerated)
    assert regenerated["summary"]["trace_digest"] == trace_digest_from_rows(regenerated["rows"])


def test_consecutive_pipeline_runs_are_identical() -> None:
    """Back-to-back rebuild-and-run emissions match, proving a stable pipeline path."""
    first = _build_and_run()
    second = _build_and_run()
    assert first["summary"]["trace_digest"] == second["summary"]["trace_digest"]
    assert first["rows"] == second["rows"]


def test_subtree_base_ladder_driver_sensitivity() -> None:
    """Changing the subtree_base ladder in source changes the emitted inode_hex via quotactl."""
    baseline = _build_and_run()
    original_seal = _rows_by_id(baseline)["subtree_base"]["inode_hex"]
    original_digest = baseline["summary"]["trace_digest"]

    main_src = MAIN_RS.read_text(encoding="utf-8")
    with _patched_text(MAIN_RS, _bump_subtree_base_ladder_tail_step(main_src)):
        mutated = _build_and_run()

    mutated_row = _rows_by_id(mutated)["subtree_base"]
    assert mutated_row["inode_hex"] != original_seal
    assert mutated["summary"]["trace_digest"] != original_digest
    assert mutated["summary"]["trace_digest"] == trace_digest_from_rows(mutated["rows"])


def test_fold_bits_ablation_breaks_coherence() -> None:
    """Reverting inode fold to the shipped broken form breaks coherent quota output."""
    tie_src = TIE_RS.read_text(encoding="utf-8")
    assert _fold_key_uses_full_lineage(tie_src), "repaired fold_key missing for ablation test"
    with _patched_text(TIE_RS, _apply_broken_fold_key(tie_src)):
        report = _build_and_run()
    _assert_not_fully_coherent(report)


def test_dual_crate_ablation_breaks_pipeline() -> None:
    """Reverting quota cache merge and inode fold fixes breaks coherent quota output."""
    tie_src = TIE_RS.read_text(encoding="utf-8")
    hold_src = HOLD_RS.read_text(encoding="utf-8")
    assert _fold_key_uses_full_lineage(tie_src), "repaired fold_key missing for ablation test"
    assert _merge_stamp_b_branch_is_repaired(hold_src), "repaired merge branch missing for ablation test"
    with _patched_text(TIE_RS, _apply_broken_fold_key(tie_src)):
        with _patched_text(HOLD_RS, _apply_broken_merge_branch(hold_src)):
            report = _build_and_run()
    _assert_not_fully_coherent(report)


def test_invalidation_order_ablation_breaks_closure() -> None:
    """Shipped-broken gate wiring with the stock helper breaks per-step migrate flags."""
    wire_src = GATE_MUX_RS.read_text(encoding="utf-8")
    broken_wire = _force_gate_first_true_at_combine(wire_src)
    with _patched_text(GATE_MUX_RS, broken_wire):
        with _patched_text(GATE_LANE_RS, SHIPPED_GATE_LANE_RS):
            report = _build_and_run()
    _assert_not_fully_coherent(report)


def test_catalog_endian_ablation_breaks_tree_ok() -> None:
    """Reverting manifest epoch decode to little-endian breaks tree closure."""
    catalog_src = CATALOG_RS.read_text(encoding="utf-8")
    assert _catalog_reads_big_endian(catalog_src), "repaired catalog endian missing for ablation test"
    with _patched_text(CATALOG_RS, _apply_broken_catalog_endian(catalog_src)):
        report = _build_and_run()
    _assert_not_fully_coherent(report)


def test_probe_tail_ablation_breaks_quota_ok() -> None:
    """Reverting tail checksum to omit the final byte breaks quota closure."""
    probe_src = PROBE_RS.read_text(encoding="utf-8")
    assert _probe_tail_includes_last_byte(probe_src), "repaired probe tail missing for ablation test"
    with _patched_text(PROBE_RS, _apply_broken_probe_tail(probe_src)):
        report = _build_and_run()
    _assert_not_fully_coherent(report)
