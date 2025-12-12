# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal

import json
import os
import subprocess
import hmac
import hashlib
import struct
from pathlib import Path

TOOL = "python /app/integrity_snapshot_tool.py"


def run(cmd):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True, text=True)
    out, err = p.communicate()
    return p.returncode, out, err


def write_file(path: Path, text: str, mode="w"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode) as f:
        f.write(text)


# ------------------------------------------------------------------------------
# Directory Setup Helpers
# ------------------------------------------------------------------------------

def setup_clean_env():
    """Reset /app/testdata directory for each test."""
    test_root = Path("/app/testdata")
    if test_root.exists():
        for p in sorted(test_root.rglob("*"), reverse=True):
            try:
                p.unlink()
            except IsADirectoryError:
                p.rmdir()
    test_root.mkdir(exist_ok=True)
    return test_root


def setup_test_directory():
    """Create canonical directory structure under /app/testdata/data."""
    test_root = setup_clean_env()
    root = test_root / "data"
    root.mkdir(parents=True, exist_ok=True)

    write_file(root / "a.txt", "hello")
    write_file(root / "b.txt", "world")
    write_file(root / "sub" / "c.txt", "nested file\n")

    return test_root, root


# ------------------------------------------------------------------------------
# UPDATED TESTS — MATCHING HARD SPEC (WITH DOCSTRINGS)
# ------------------------------------------------------------------------------

def test_snapshot_creates_manifest_hmac_and_index():
    """Snapshot should create manifest.json, manifest.hmac, and index, and contain correct fields."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    cmd = (
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {manifest} "
        f"--hmac {hmac_file} "
        f"--index {index_file} "
        f"--key {key}"
    )
    code, out, err = run(cmd)

    assert code == 0, f"Snapshot failed: {out}\n{err}"
    assert manifest.exists(), "Manifest file missing"
    assert hmac_file.exists(), "HMAC file missing"
    assert index_file.exists(), "Index file missing"

    data = json.loads(manifest.read_text())
    assert "records" in data
    assert "root_content" in data
    assert "root_meta" in data
    assert len(data["records"]) == 3


def test_snapshot_outputs_message():
    """Snapshot should print confirmation output beginning with 'Snapshot complete'."""
    test_root, data_dir = setup_test_directory()
    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "k"
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 0
    assert out.strip().startswith("Snapshot complete")


def test_verify_passes_on_unchanged_directory():
    """Verification should succeed with exit code 0 when the directory is unmodified."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    # Snapshot
    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    # Verify
    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 0
    assert out.strip() == "VERIFIED"


def test_verify_detects_modified_file():
    """Verifier should detect content changes and return code 4 with CONTENT_MISMATCH."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    write_file(data_dir / "a.txt", "tampered data")

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "CONTENT_MISMATCH a.txt" in out


def test_verify_detects_missing_file():
    """Verifier should detect missing files and report MISSING <file> with exit code 4."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    os.remove(data_dir / "b.txt")

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "MISSING b.txt" in out


def test_verify_detects_extra_file():
    """Verifier should detect unexpected files not present in manifest and report UNEXPECTED <file>."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    write_file(data_dir / "extra.bin", "surprise!")

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "UNEXPECTED extra.bin" in out


def test_manifest_tampering_fails_before_diffing():
    """Verifier must reject tampered manifest before diffing the directory."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    data = json.loads(manifest.read_text())
    data["root_content"] = "00" * 32
    manifest.write_text(json.dumps(data, separators=(",", ":")))

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "Integrity failure" in (out + err)

def test_strict_mode_rejects_invalid_manifest_json():
    """Strict mode must reject a manifest file that contains malformed JSON."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "manifest.json"
    hmac_file = test_root / "manifest.hmac"
    index_file = test_root / "manifest.idx"
    key = "supersecretkey"

    manifest.write_text("{not valid json")
    hmac_file.write_text("deadbeef")
    index_file.write_bytes(b"IDXv1.0\n\x00\x00\x00\x00")  # Minimal but valid header for index

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} "
        f"--key {key} --strict"
    )

    assert code == 3
    assert "malformed" in (out + err).lower()


def test_merkle_deterministic():
    """Two directories with identical content but different file order must produce identical Merkle roots."""
    Path("/app/testdata1").mkdir(exist_ok=True)
    Path("/app/testdata2").mkdir(exist_ok=True)

    Path("/app/testdata1/a.txt").write_text("one")
    Path("/app/testdata1/b.txt").write_text("two")

    Path("/app/testdata2/b.txt").write_text("two")
    Path("/app/testdata2/a.txt").write_text("one")

    manifest1 = Path("/app/manifest1.json")
    manifest2 = Path("/app/manifest2.json")
    h1 = Path("/app/h1.mac")
    h2 = Path("/app/h2.mac")
    i1 = Path("/app/i1.idx")
    i2 = Path("/app/i2.idx")

    key = "k"

    run(f"{TOOL} snapshot /app/testdata1 --manifest {manifest1} --hmac {h1} --index {i1} --key {key}")
    run(f"{TOOL} snapshot /app/testdata2 --manifest {manifest2} --hmac {h2} --index {i2} --key {key}")

    d1 = json.loads(manifest1.read_text())
    d2 = json.loads(manifest2.read_text())

    assert d1["root_content"] == d2["root_content"]
    assert d1["root_meta"] == d2["root_meta"]


def test_sorted_mismatches():
    """Verify output mismatch ordering: MISSING, UNEXPECTED, META_MISMATCH, CONTENT_MISMATCH (sorted within each category)."""
    Path("/app/sm").mkdir(exist_ok=True)
    Path("/app/sm/a.txt").write_text("A")
    Path("/app/sm/b.txt").write_text("B")

    run(
        f"{TOOL} snapshot /app/sm --manifest /app/sm_m.json "
        f"--hmac /app/sm_h --index /app/sm_i --key k"
    )

    # Create all mismatch types
    Path("/app/sm/c.txt").write_text("C")   # UNEXPECTED
    Path("/app/sm/a.txt").write_text("AA")  # META and CONTENT mismatches
    Path("/app/sm/b.txt").unlink()         # MISSING

    code, out, err = run(
        f"{TOOL} verify /app/sm --manifest /app/sm_m.json "
        f"--hmac /app/sm_h --index /app/sm_i --key k"
    )

    assert code == 4
    lines = [x for x in out.strip().split("\n") if x]
    assert lines == [
        "MISSING b.txt",
        "UNEXPECTED c.txt",
        "META_MISMATCH a.txt",
        "CONTENT_MISMATCH a.txt",
    ]


def test_strict_mode_inconsistent_fields():
    """Strict mode must reject a manifest whose fields are structurally valid JSON but semantically incorrect."""
    Path("/app/td").mkdir(exist_ok=True)
    Path("/app/td/x.txt").write_text("ok")

    manifest = Path("/app/bad_manifest.json")
    manifest.write_text(json.dumps({"records": "not-a-list", "root_content": 123, "root_meta": 456}))

    hmac_file = Path("/app/h_bad")
    hmac_file.write_text("deadbeef")

    index_file = Path("/app/i_bad")
    index_file.write_bytes(b"IDXv1.0\n\x00\x00\x00\x00")

    code, out, err = run(
        f"{TOOL} verify /app/td --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} "
        f"--key test --strict"
    )

    assert code == 3


def test_strict_manifest_extra_field_rejected():
    """Strict mode must reject a manifest containing unknown fields."""
    test_root, data_dir = setup_test_directory()
    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}")

    data = json.loads(manifest.read_text())
    data["extra"] = "nope"
    manifest.write_text(json.dumps(data, separators=(",", ":")))

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_strict_manifest_whitespace_fails():
    """Strict mode should reject manifests containing any leading whitespace."""
    test_root, data_dir = setup_test_directory()
    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}")
    manifest.write_text(" " + manifest.read_text())

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_flag_order_enforced():
    """Flag order must be strictly enforced; placing --key before --hmac or --index must exit with 2."""
    test_root, data_dir = setup_test_directory()

    code, out, err = run(
        f"{TOOL} snapshot {data_dir} --manifest {test_root/'m.json'} "
        f"--key k --hmac {test_root/'h.mac'} --index {test_root/'i.idx'}"
    )
    assert code == 2


def test_duplicate_flag_rejected():
    """Repeating any flag must cause a usage error (exit 2)."""
    test_root, data_dir = setup_test_directory()

    code, out, err = run(
        f"{TOOL} snapshot {data_dir} --manifest {test_root/'m.json'} "
        f"--manifest {test_root/'m2.json'} --hmac {test_root/'h.mac'} --index {test_root/'i.idx'} --key k"
    )
    assert code == 2


def test_repeated_strict_flag_rejected():
    """Repeating --strict must cause a usage error (exit 2)."""
    test_root, data_dir = setup_test_directory()
    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}")

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict --strict"
    )
    assert code == 2


def test_symlink_ignored():
    """Symlinks must not be included in manifest; count of records should exclude them."""
    test_root, data_dir = setup_test_directory()

    target = data_dir / "a.txt"
    link = data_dir / "link_to_a"

    if link.exists():
        link.unlink()
    os.symlink(target, link)

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}")

    data = json.loads(manifest.read_text())
    assert len(data["records"]) == 3  # symlink should not count as file record

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 0

def test_unknown_flag_snapshot_exit_2():
    """Using an unknown flag during snapshot must trigger a usage error (exit code 2)."""
    test_root, data_dir = setup_test_directory()

    code, out, err = run(
        f"{TOOL} snapshot {data_dir} --manifest {test_root/'m.json'} "
        f"--hmac {test_root/'h.mac'} --index {test_root/'i.idx'} --key k --weird"
    )

    assert code == 2


def test_unknown_flag_verify_exit_2():
    """Using an unknown flag during verify must trigger a usage error (exit code 2)."""
    test_root, data_dir = setup_test_directory()

    run(
        f"{TOOL} snapshot {data_dir} --manifest {test_root/'m.json'} "
        f"--hmac {test_root/'h.mac'} --index {test_root/'i.idx'} --key k"
    )

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {test_root/'m.json'} "
        f"--hmac {test_root/'h.mac'} --index {test_root/'i.idx'} --key k --oops"
    )

    assert code == 2


def test_missing_manifest_non_strict_exit_4():
    """If the manifest is missing in non-strict mode, verify must exit with code 4 (integrity failure)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    manifest.unlink()

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4


def test_missing_manifest_strict_exit_3():
    """In strict mode, a missing manifest must be treated as structural failure and return exit code 3."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"

    key = "k"

    manifest.write_text("{}")
    hmac_file.write_text("deadbeef")
    index_file.write_bytes(b"IDXv1.0\n\x00\x00\x00\x00")

    manifest.unlink()

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key} --strict"
    )

    assert code == 3


def test_missing_index_non_strict_exit_4():
    """Missing index file in non-strict mode should be treated as integrity failure (exit 4)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    index_file.unlink()

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key}"
    )

    assert code == 4


def test_missing_index_strict_exit_3():
    """In strict mode, missing index must return structural failure exit code 3."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    index_file.unlink()

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key} --strict"
    )

    assert code == 3


def test_hmac_mismatch_message():
    """Verifier must detect mismatched HMAC tags and report an integrity failure with exit code 4."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    hmac_file.write_text("deadbeef")

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key}"
    )

    assert code == 4
    assert "Integrity failure" in (out + err)


def test_root_mismatch_message():
    """Verifier must detect mismatched Merkle roots and print ROOT_MISMATCH, exiting with code 4."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    data = json.loads(manifest.read_text())
    data["root_content"] = "00" * 32
    manifest.write_text(json.dumps(data, separators=(",", ":")))

    new_tag = hmac.new(
        key.encode(),
        f"{data['root_content']}{data['root_meta']}".encode(),
        hashlib.sha256,
    ).hexdigest()

    hmac_file.write_text(new_tag)

    code, out, err = run(
        f"{TOOL} verify {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key}"
    )

    assert code == 4
    assert "ROOT_MISMATCH" in (out + err)


def test_case_insensitive_duplicate_exit_5():
    """Snapshot must reject directories where two files differ only by case, returning exit code 5."""
    Path("/app/dup").mkdir(exist_ok=True)

    Path("/app/dup/foo.txt").write_text("a")
    Path("/app/dup/FOO.TXT").write_text("b")  # Case-insensitive duplicate

    code, out, err = run(
        f"{TOOL} snapshot /app/dup --manifest /app/dup_m.json "
        f"--hmac /app/dup_h --index /app/dup_i --key k"
    )

    assert code == 5


def test_control_character_in_path_exit_6():
    """Snapshot must reject files whose path contains control characters (exit code 6)."""
    Path("/app/ctrl").mkdir(exist_ok=True)

    bad = Path("/app/ctrl/bad\nname.txt")
    bad.write_text("x")

    code, out, err = run(
        f"{TOOL} snapshot /app/ctrl --manifest /app/ctrl_m.json "
        f"--hmac /app/ctrl_h --index /app/ctrl_i --key k"
    )

    assert code == 6


def test_trailing_bytes_in_index():
    """Strict mode must reject index files containing trailing bytes (exit code 3)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    # Append illegal trailing bytes
    index_file.write_bytes(index_file.read_bytes() + b"X")

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )

    assert code == 3


def test_bad_index_magic_strict_vs_non_strict():
    """Corrupted index magic must cause exit 4 in non-strict mode and exit 3 in strict mode."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    raw = bytearray(index_file.read_bytes())
    raw[0] = 0x00  # corrupt magic
    index_file.write_bytes(bytes(raw))

    # Non-strict
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 4

    # Strict
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_index_count_mismatch_strict_vs_non_strict():
    """If index record count mismatches manifest, exit 4 in non-strict mode and exit 3 in strict mode."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    # Overwrite count to zero
    raw = bytearray(index_file.read_bytes())
    raw[len(b"IDXv1.0\n") : len(b"IDXv1.0\n") + 4] = struct.pack(">I", 0)
    index_file.write_bytes(bytes(raw))

    # Non-strict
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 4

    # Strict
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_strict_manifest_trailing_newline_fails():
    """Strict mode must reject manifest files that contain trailing newlines."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    manifest.write_text(manifest.read_text() + "\n")  # add trailing newline

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )

    assert code == 3


def test_both_meta_and_content_reported():
    """Changing file content must produce both META_MISMATCH and CONTENT_MISMATCH for that file."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    write_file(data_dir / "a.txt", "tampered data again")

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "META_MISMATCH a.txt" in out
    assert "CONTENT_MISMATCH a.txt" in out


def test_index_uses_sha256_of_decoded_sha256_meta():
    """Index must store SHA256(raw bytes of sha256_meta), NOT SHA256(hex string)."""
    Path("/app/ix").mkdir(exist_ok=True)
    Path("/app/ix/a.txt").write_text("data")

    manifest = Path("/app/ix/m.json")
    hmac_file = Path("/app/ix/h.mac")
    index_file = Path("/app/ix/i.idx")
    key = "k"

    # Snapshot
    code, out, err = run(
        f"{TOOL} snapshot /app/ix --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 0

    manifest_data = json.loads(manifest.read_text())
    record = manifest_data["records"][0]
    sha256_meta_hex = record["sha256_meta"]
    sha256_meta_raw = bytes.fromhex(sha256_meta_hex)

    expected_digest = hashlib.sha256(sha256_meta_raw).digest()

    data = index_file.read_bytes()
    pos = 8                     # Magic
    count = struct.unpack(">I", data[pos:pos+4])[0]
    pos += 4
    assert count == 1

    path_len = struct.unpack(">H", data[pos:pos+2])[0]
    pos += 2
    pos += path_len            # skip path
    pos += 16                  # skip size + mtime

    got_digest = data[pos:pos+32]

    assert got_digest == expected_digest, (
        "Index digest must be SHA256(decoded_meta) not SHA256(hex-STRING bytes."
    )


def test_index_rejects_sha256_of_hex_string_bytes():
    """Index verifier must detect wrong digest (SHA256 of hex string), returning 4 in non-strict and 3 in strict."""
    Path("/app/ix2").mkdir(exist_ok=True)
    Path("/app/ix2/a.txt").write_text("data")

    manifest = Path("/app/ix2/m.json")
    hmac_file = Path("/app/ix2/h.mac")
    index_file = Path("/app/ix2/i.idx")
    key = "k"

    run(
        f"{TOOL} snapshot /app/ix2 --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    manifest_data = json.loads(manifest.read_text())
    sha256_meta_hex = manifest_data["records"][0]["sha256_meta"]

    wrong = hashlib.sha256(sha256_meta_hex.encode()).digest()  # WRONG digest

    raw = bytearray(index_file.read_bytes())

    pos = 8 + 4 + 2  # magic + count + path_length
    pos += len("a.txt")
    pos += 16  # skip size + mtime
    raw[pos:pos+32] = wrong

    index_file.write_bytes(bytes(raw))

    # NON-STRICT
    code, out, err = run(
        f"{TOOL} verify /app/ix2 --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 4

    # STRICT
    code, out, err = run(
        f"{TOOL} verify /app/ix2 --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_strict_flag_not_at_end_exit_2():
    """--strict must always appear last; if placed mid-command, exit code must be 2."""
    Path("/app/sfe").mkdir(exist_ok=True)
    Path("/app/sfe/a.txt").write_text("x")

    run(f"{TOOL} snapshot /app/sfe --manifest /app/m.json "
        f"--hmac /app/h --index /app/i --key k")

    code, out, err = run(
        f"{TOOL} verify /app/sfe --manifest /app/m.json "
        f"--hmac /app/h --index /app/i --key k --strict --hmac /app/h"
    )

    assert code == 2


def test_strict_flag_before_key_exit_2():
    """--strict must not appear before --key; this must produce usage error exit code 2."""
    Path("/app/sfe2").mkdir(exist_ok=True)
    Path("/app/sfe2/a.txt").write_text("x")

    run(f"{TOOL} snapshot /app/sfe2 --manifest /app/m.json "
        f"--hmac /app/h --index /app/i --key k")

    code, out, err = run(
        f"{TOOL} verify /app/sfe2 --manifest /app/m.json "
        f"--hmac /app/h --index /app/i --strict --key k"
    )

    assert code == 2


def test_snapshot_exact_output_format():
    """Snapshot output must contain exactly two lines: 'Snapshot complete' and 'Exit code: 0'."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"

    key = "k"

    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {manifest} --hmac {hmac_file} "
        f"--index {index_file} --key {key}"
    )

    assert code == 0

    lines = out.strip().split("\n")
    assert len(lines) == 2, "Snapshot output must contain exactly two lines"
    assert lines[0] == "Snapshot complete"
    assert lines[1] == "Exit code: 0"


def test_snapshot_mtime_normalized_to_zero():
    """Every record mtime MUST be exactly '0.000000', ignoring filesystem timestamps."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"

    key = "k"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    data = json.loads(manifest.read_text())

    for rec in data["records"]:
        assert rec["mtime"] == 0.0, "mtime must be normalized to exactly 0.0 (not actual FS value)"

def test_snapshot_canonical_paths_never_start_with_dot_slash():
    """Canonical paths must not contain leading './' or any OS-specific separators."""
    test_root, data_dir = setup_test_directory()

    # Create a weird path that COULD appear as './sub/../a.txt'
    nested = data_dir / "sub" / ".." / "./a.txt"
    nested.write_text("hello-again")

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key x"
    )

    recs = json.loads(manifest.read_text())["records"]
    paths = [r["path"] for r in recs]

    for p in paths:
        assert not p.startswith("./"), f"Path should not begin with './': {p}"
        assert "\\" not in p, f"Path must use forward slashes only: {p}"


def test_invalid_utf8_metadata_exit_6():
    """Snapshot must reject files whose UTF-8 metadata encoding is invalid."""
    Path("/app/badutf").mkdir(exist_ok=True)

    # Create a filename containing invalid surrogate code units
    bad = Path("/app/badutf").joinpath("bad_\udcff.txt")

    # Write using surrogateescape so the file gets created
    with bad.open("wb") as f:
        f.write(b"x")

    code, out, err = run(
        f"{TOOL} snapshot /app/badutf --manifest /app/u_m.json "
        f"--hmac /app/u_h --index /app/u_i --key k"
    )

    assert code == 6


def test_non_strict_ignores_extra_manifest_fields():
    """Non-strict verify must ignore extra manifest fields and still verify correctly."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    # Inject an extra field
    data = json.loads(manifest.read_text())
    data["extra"] = "ignored"
    manifest.write_text(json.dumps(data, separators=(",", ":")))

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 0
    assert out.strip() == "VERIFIED"


def test_index_path_mismatch_detected():
    """Verifier must detect path mismatches between index and manifest."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    # Corrupt the path length and path bytes
    raw = bytearray(index_file.read_bytes())
    pos = 8 + 4  # magic + count
    raw[pos:pos+2] = struct.pack(">H", 1)  # new length
    raw[pos+2:pos+3] = b"Z"                # bogus path "Z"
    index_file.write_bytes(bytes(raw))

    # Non-strict → 4
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 4

    # Strict → 3
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_index_mtime_mismatch_detected():
    """Verifier must detect mismatched mtime_us in index vs manifest-derived metadata."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root / "m.json"
    hmac_file = test_root / "h.mac"
    index_file = test_root / "i.idx"
    key = "k"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    raw = bytearray(index_file.read_bytes())
    pos = 8 + 4 + 2               # after magic + count + path_length
    first_path = "a.txt".encode()
    pos += len(first_path)
    raw[pos:pos+8] = struct.pack(">Q", 12345678)  # inject wrong mtime_us
    index_file.write_bytes(bytes(raw))

    # Non-strict → 4
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )
    assert code == 4

    # Strict → 3
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_snapshot_missing_manifest_flag_exit_2():
    """Snapshot must fail with exit 2 if --manifest is missing."""
    test_root, data_dir = setup_test_directory()
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--hmac {test_root/'h'} --index {test_root/'i'} --key k"
    )
    assert code == 2


def test_snapshot_missing_hmac_flag_exit_2():
    test_root, data_dir = setup_test_directory()
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {test_root/'m.json'} --index {test_root/'i'} --key k"
    )
    assert code == 2


def test_snapshot_missing_index_flag_exit_2():
    test_root, data_dir = setup_test_directory()
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {test_root/'m.json'} --hmac {test_root/'h'} --key k"
    )
    assert code == 2


def test_snapshot_missing_key_flag_exit_2():
    test_root, data_dir = setup_test_directory()
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {test_root/'m.json'} --hmac {test_root/'h'} "
        f"--index {test_root/'i'}"
    )
    assert code == 2


def test_snapshot_extra_argument_exit_2():
    """Extra args after flags must cause a usage error (exit 2)."""
    test_root, data_dir = setup_test_directory()
    code, out, err = run(
        f"{TOOL} snapshot {data_dir} "
        f"--manifest {test_root/'m'} --hmac {test_root/'h'} "
        f"--index {test_root/'i'} --key k extra_arg"
    )
    assert code == 2

def test_verify_extra_argument_exit_2():
    """Extra args after --strict or end of verify must cause exit 2."""
    test_root, data_dir = setup_test_directory()
    manifest = test_root/"m"
    hmac_file = test_root/"h"
    index_file = test_root/"i"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k")

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k extra"
    )
    assert code == 2


def test_snapshot_ignores_fifo():
    """Snapshot must ignore FIFOs and only count regular files."""
    test_root, data_dir = setup_test_directory()

    fifo_path = data_dir / "fifo_file"
    os.mkfifo(fifo_path)

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k")

    recs = json.loads(manifest.read_text())["records"]
    # FIFO should not count
    assert len(recs) == 3


def test_verify_fifo_unexpected():
    """Unexpected FIFO must be reported under UNEXPECTED <path>."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    fifo_path = data_dir / "fifo_add"
    os.mkfifo(fifo_path)

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "UNEXPECTED fifo_add" in out


def test_index_invalid_utf8_path_strict_vs_non_strict():
    """Invalid UTF-8 path bytes in index must cause exit 4 (non-strict) or 3 (strict)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k")

    raw = bytearray(index_file.read_bytes())
    pos = 8 + 4  # magic + count
    raw[pos:pos+2] = struct.pack(">H", 1)  # force path length = 1
    raw[pos+2:pos+3] = b"\xFF"             # invalid UTF-8 byte

    index_file.write_bytes(bytes(raw))

    # Non-strict → 4
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k"
    )
    assert code == 4

    # Strict → 3
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k --strict"
    )
    assert code == 3


def test_sorted_mismatches_category_priority_over_alphabet():
    """Mismatch categories must be grouped by category even if alphabet order differs."""
    base = Path("/app/sm2")
    base.mkdir(exist_ok=True)
    (base/"z.txt").write_text("Z")
    (base/"a.txt").write_text("A")
    (base/"m1.txt").write_text("meta")
    (base/"b1.txt").write_text("content")

    run(f"{TOOL} snapshot /app/sm2 --manifest /app/sm2_m.json "
        f"--hmac /app/sm2_h --index /app/sm2_i --key k")

    # Inject mismatches:
    (base/"z.txt").unlink()                 # missing
    (base/"alpha_extra.txt").write_text("X")  # unexpected
    (base/"m1.txt").write_text("changed")   # meta & content mismatch
    (base/"b1.txt").write_text("changed2")  # content mismatch

    code, out, err = run(
        f"{TOOL} verify /app/sm2 --manifest /app/sm2_m.json "
        f"--hmac /app/sm2_h --index /app/sm2_i --key k"
    )

    lines = [line for line in out.strip().split("\n") if line]
    assert lines == [
        "MISSING z.txt",
        "UNEXPECTED alpha_extra.txt",
        "META_MISMATCH m1.txt",
        "CONTENT_MISMATCH b1.txt",
        "CONTENT_MISMATCH m1.txt",
    ]


def test_strict_manifest_space_after_comma_rejected():
    """Strict mode rejects any JSON spacing not matching json.dumps(separators)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    data = json.loads(manifest.read_text())
    # introduce space
    manifest.write_text(json.dumps(data).replace(",", ", "))

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key} --strict"
    )
    assert code == 3


def test_index_truncated_fails():
    """Truncated index file must cause exit 4 (non-strict) or 3 (strict)."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k")

    raw = index_file.read_bytes()
    truncated = raw[:-10]  # remove tail bytes
    index_file.write_bytes(truncated)

    # non-strict → 4
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k"
    )
    assert code == 4

    # strict → 3
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key k --strict"
    )
    assert code == 3


def test_snapshot_directory_argument_must_be_directory():
    """Snapshot must reject when <directory> is not a directory."""
    file_path = Path("/app/notdir")
    file_path.write_text("x")

    code, out, err = run(
        f"{TOOL} snapshot {file_path} "
        f"--manifest /app/m --hmac /app/h --index /app/i --key k"
    )
    assert code == 2


def test_verify_directory_argument_must_be_directory():
    """Verify must reject when <directory> is not a directory."""
    fp = Path("/app/notdir2")
    fp.write_text("x")

    # Fake manifest & index so CLI parsing succeeds until directory check
    Path("/app/m2").write_text("{}")
    Path("/app/h2").write_text("deadbeef")
    Path("/app/i2").write_bytes(b"IDXv1.0\n\x00\x00\x00\x00")

    code, out, err = run(
        f"{TOOL} verify {fp} --manifest /app/m2 "
        f"--hmac /app/h2 --index /app/i2 --key k"
    )
    assert code == 2


def test_hmac_checked_before_index_parsing():
    """Verifier must detect HMAC mismatch before detecting index corruption."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"m.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"
    key = "k"

    run(
        f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    # Tamper HMAC first
    hmac_file.write_text("deadbeef")

    # NOW severely corrupt the index file
    index_file.write_bytes(b"BADBADBAD")

    # Expected: HMAC failure (exit 4), not index failure
    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4
    assert "Integrity failure" in (out + err)


def test_manifest_record_count_mismatch_detected():
    """Verifier must detect when manifest record list size differs from actual files."""
    test_root, data_dir = setup_test_directory()

    manifest = test_root/"mm.json"
    hmac_file = test_root/"h.mac"
    index_file = test_root/"i.idx"
    key = "k"

    run(f"{TOOL} snapshot {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}")

    data = json.loads(manifest.read_text())
    # Remove a record from manifest
    data["records"] = data["records"][:-1]
    manifest.write_text(json.dumps(data, separators=(",", ":")))

    code, out, err = run(
        f"{TOOL} verify {data_dir} --manifest {manifest} "
        f"--hmac {hmac_file} --index {index_file} --key {key}"
    )

    assert code == 4  # mismatch must be detected
