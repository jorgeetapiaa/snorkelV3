# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal


import ast
import json
import hashlib
import subprocess
from pathlib import Path
import pytest
import os

TOOL = "/app/merkle_membership_tool.py"
TOOL_PATH = Path(TOOL)


def run(cmd):
    """
    Execute a shell command with working directory forced to /app.

    Returns:
        (exit_code, stdout_str, stderr_str)
    """
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        text=True,
        cwd="/app"      # <---- FORCE WORKDIR
    )
    out, err = p.communicate()
    return p.returncode, out.strip(), err.strip()


def run_raw(cmd):
    """Run command without stripping output to check exact newlines."""
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=True,
        text=True,
        cwd="/app"
    )
    out, err = p.communicate()
    return p.returncode, out, err


def sha256_hex(data: bytes) -> str:
    """Return lowercase sha256 hex digest for given bytes."""
    return hashlib.sha256(data).hexdigest()


def merkle_root_hex(leaf_hexes):
    """
    Compute Merkle root (hex) and height from a list of leaf hex strings,
    duplicating the final node on odd levels.
    """
    nodes = [bytes.fromhex(h) for h in leaf_hexes]
    height = 0
    while len(nodes) > 1:
        nxt = []
        for i in range(0, len(nodes), 2):
            left = nodes[i]
            right = nodes[i+1] if i+1 < len(nodes) else nodes[i]
            nxt.append(hashlib.sha256(left + right).digest())
        nodes = nxt
        height += 1
    return nodes[0].hex(), height


def with_required_fields(data):
    """Attach required algorithm/version defaults without mutating input."""
    base = dict(data)
    base.setdefault("algorithm", "sha256")
    base.setdefault("version", 1)
    return base


@pytest.fixture
def tmpdir_path():
    """
    Provide /app/tests_tmp/<random> as the workspace for this test.
    Ensures all test artifacts live inside /app.
    """
    base = Path("/app/tests_tmp")
    base.mkdir(exist_ok=True)

    # Create a unique folder per test
    tdir = base / os.urandom(8).hex()
    tdir.mkdir()
    return tdir


def read_tool_source():
    """Return the tool source as UTF-8 text."""
    return TOOL_PATH.read_text(encoding="utf-8", errors="ignore")


def parse_tool_ast():
    """Parse the tool source into an AST."""
    return ast.parse(read_tool_source())


# CLI METADATA & FLAG VALIDATION

def test_unknown_subcommand(tmpdir_path):
    """Ensure unknown subcommands result in exit code 2."""
    code, out, err = run_raw(f"python {TOOL} nonsense")
    assert code == 2
    assert out == ""
    assert err == ""


def test_no_subcommand(tmpdir_path):
    """Calling tool with no subcommand must exit 2."""
    code, out, err = run_raw(f"python {TOOL}")
    assert code == 2
    assert out == ""
    assert err == ""


def test_missing_required_flags_verify_segment(tmpdir_path):
    """Missing required flags must produce exit 2."""
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob a")
    assert code == 2
    assert out == ""
    assert err == ""


def test_missing_required_flags_batch_range(tmpdir_path):
    """Batch mode without --input must exit 2."""
    code, out, err = run_raw(f"python {TOOL} batch-range-verify")
    assert code == 2
    assert out == ""
    assert err == ""


def test_missing_value_for_flag(tmpdir_path):
    """Flags that expect a value must error when omitted."""
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob")
    assert code == 2
    assert out == ""
    assert err == ""


def test_duplicate_flags(tmpdir_path):
    """Duplicate flags must cause exit 2."""
    code, out, err = run_raw(
        f"python {TOOL} verify-segment --blob x --blob y --proof p"
    )
    assert code == 2
    assert out == ""
    assert err == ""


def test_unknown_flag(tmpdir_path):
    """Unknown flags must cause exit 2."""
    code, out, err = run_raw(
        f"python {TOOL} verify-segment --blob x --proof p --wat"
    )
    assert code == 2
    assert out == ""
    assert err == ""


# GLOBAL / FILE CONSTRAINTS

def test_single_solution_file_exists(tmpdir_path):
    """Solution must live at /app/merkle_membership_tool.py."""
    assert TOOL_PATH.is_file()


def test_no_disallowed_cli_libs(tmpdir_path):
    """argparse/optparse/getopt must not be used."""
    content = read_tool_source()
    for banned in ("argparse", "optparse", "getopt"):
        assert banned not in content


def test_no_nondeterministic_deps(tmpdir_path):
    """Program must not depend on env/time/random/locale sources."""
    content = read_tool_source()
    banned_snippets = [
        "import random",
        "from random",
        "import time",
        "from time",
        "import datetime",
        "from datetime",
        "import locale",
        "from locale",
        "os.environ",
        "getenv(",
        "urandom(",
    ]
    assert not any(snippet in content for snippet in banned_snippets)


def test_allowed_imports_only(tmpdir_path):
    """Only sys/json/hashlib/os imports are permitted; no from-imports."""
    tree = parse_tool_ast()
    allowed = {"sys", "json", "hashlib", "os"}
    seen = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            pytest.fail("from-imports are disallowed")
        if isinstance(node, ast.Import):
            for alias in node.names:
                seen.add(alias.name)
    assert seen <= allowed


def test_single_class_and_staticmethods(tmpdir_path):
    """There must be exactly one class (MerkleMembershipTool) and methods must be static."""
    tree = parse_tool_ast()
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    assert len(classes) == 1
    assert classes[0].name == "MerkleMembershipTool"
    top_level_funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert not top_level_funcs
    for node in classes[0].body:
        if isinstance(node, ast.FunctionDef):
            decorator_names = {
                d.id for d in node.decorator_list if isinstance(d, ast.Name)
            }
            assert "staticmethod" in decorator_names


def test_no_banned_constructs(tmpdir_path):
    """No try/except, with, lambdas, or comprehensions; no tabs."""
    src = read_tool_source()
    assert "\t" not in src
    tree = parse_tool_ast()
    banned = (
        ast.Try,
        ast.With,
        ast.AsyncWith,
        ast.ListComp,
        ast.DictComp,
        ast.SetComp,
        ast.GeneratorExp,
        ast.Lambda,
    )
    for node in ast.walk(tree):
        assert not isinstance(node, banned)


def test_methods_prefixed_mm(tmpdir_path):
    """All helper methods must be prefixed with mm_ and belong to the single class."""
    tree = parse_tool_ast()
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    assert len(classes) == 1
    for node in classes[0].body:
        if isinstance(node, ast.FunctionDef):
            assert node.name.startswith("mm_")


def test_verify_segment_flag_order(tmpdir_path):
    """verify-segment flags must appear strictly in blob→proof→strict order."""
    blob = tmpdir_path / "blob.bin"
    proof = tmpdir_path / "proof.json"
    blob.write_bytes(b"A"*1024)
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --proof {proof} --blob {blob}")
    assert code == 2
    assert out == ""
    assert err == ""


def test_verify_segment_strict_padding_order(tmpdir_path):
    """--strict-chunk-padding must only appear after --proof."""
    blob = tmpdir_path / "blob.bin"
    proof = tmpdir_path / "proof.json"
    blob.write_bytes(b"A"*1024)
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))

    code, out, err = run_raw(
        f"python {TOOL} verify-segment --blob {blob} --strict-chunk-padding --proof {proof}"
    )
    assert code == 2
    assert out == ""
    assert err == ""


def test_batch_flag_order(tmpdir_path):
    """batch-range-verify must receive --input before optional flags."""
    batch = tmpdir_path / "batch.json"
    batch.write_text("[]")
    code, out, err = run_raw(f"python {TOOL} batch-range-verify --strict-chunk-padding --input {batch}")
    assert code == 2
    assert out == ""
    assert err == ""


def test_rejects_extra_args_verify_segment(tmpdir_path):
    """Any extra args beyond the strict pattern must exit 2 with no output."""
    blob = tmpdir_path / "blob.bin"
    proof = tmpdir_path / "proof.json"
    blob.write_bytes(b"A"*1024)
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))
    code, out, err = run_raw(
        f"python {TOOL} verify-segment --blob {blob} --proof {proof} extra"
    )
    assert code == 2
    assert out == ""
    assert err == ""


def test_rejects_extra_args_batch(tmpdir_path):
    """batch-range-verify must reject trailing arguments."""
    batch = tmpdir_path / "batch.json"
    batch.write_text("[]")
    code, out, err = run_raw(
        f"python {TOOL} batch-range-verify --input {batch} trailing"
    )
    assert code == 2
    assert out == ""
    assert err == ""

# PROOF STRUCTURE VALIDATION (EXIT 3)

def test_malformed_json(tmpdir_path):
    """Malformed JSON must cause exit 3."""
    proof = tmpdir_path / "bad.json"
    proof.write_text("{not json}")

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"0" * 2048)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_empty_json_file(tmpdir_path):
    """Empty proof file must be treated as structural exit 3, not crash."""
    proof = tmpdir_path / "bad.json"
    proof.write_text("")
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"0"*1024)
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3
    assert out == ""
    assert err == ""


def test_proof_utf8_decode_failure(tmpdir_path):
    """Non-UTF8 proof content must produce structural exit 3 without traceback."""
    proof = tmpdir_path / "bad.json"
    proof.write_bytes(b"\xff\xfe\xfa")
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3
    assert out == ""
    assert err == ""


def test_missing_required_fields(tmpdir_path):
    """Missing required proof fields must cause exit 3."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps({"segment_start": 0}))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"0" * 2048)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_no_extra_top_level_keys(tmpdir_path):
    """Proof must not carry extra keys beyond the allowed schema."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
        "extra": "nope",
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_invalid_hex_format(tmpdir_path):
    """Hashes must be lowercase 64-hex strings; invalid hex → exit 3."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["zzzz"],  # invalid
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_chunk_count_mismatch(tmpdir_path):
    """chunk_count must equal len(leaf_hashes)."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 2048,
        "leaf_hashes": ["a"*64],
        "chunk_count": 2,  # mismatch
        "siblings": [],
        "tree_height": 1,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_segment_length_mismatch(tmpdir_path):
    """segment_length must equal chunk_count*1024 exactly."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1000,  # invalid
        "leaf_hashes": ["a"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_sibling_height_not_sorted(tmpdir_path):
    """Sibling heights must be strictly ascending."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["a"*64],
        "chunk_count": 1,
        "siblings": [
            {"hash": "b"*64, "side": "left", "height": 2},
            {"hash": "c"*64, "side": "left", "height": 1},  # out of order
        ],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_duplicate_sibling_heights(tmpdir_path):
    """Siblings cannot share the same height."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["a"*64],
        "chunk_count": 1,
        "siblings": [
            {"hash": "b"*64, "side": "left", "height": 1},
            {"hash": "c"*64, "side": "right", "height": 1},  # duplicate height
        ],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_sibling_heights_must_be_contiguous(tmpdir_path):
    """Sibling heights must form a contiguous strictly increasing run."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["a"*64],
        "chunk_count": 1,
        "siblings": [
            {"hash": "b"*64, "side": "left", "height": 0},
            {"hash": "c"*64, "side": "right", "height": 2},  # gap at height 1
        ],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_negative_segment_start(tmpdir_path):
    """segment_start must be non-negative."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": -1,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_negative_segment_length(tmpdir_path):
    """segment_length must be non-negative."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": -5,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_non_int_segment_start(tmpdir_path):
    """Non-integer fields must fail structural validation."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": "0",  # wrong type
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_non_int_chunk_count_and_tree_height(tmpdir_path):
    """chunk_count and tree_height must be integers, not strings."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": "1",
        "siblings": [],
        "tree_height": "0",
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_negative_chunk_count_and_tree_height(tmpdir_path):
    """chunk_count and tree_height must be non-negative integers."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 0,
        "leaf_hashes": [],
        "chunk_count": -1,
        "siblings": [],
        "tree_height": -1,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"")

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_zero_chunks_requires_zero_length(tmpdir_path):
    """If chunk_count is 0, segment_length must also be 0."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [],
        "chunk_count": 0,
        "siblings": [],
        "tree_height": 0,
        "root": sha256_hex(b""),
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"")

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_invalid_root_hex_format(tmpdir_path):
    """Root must be valid lowercase hex."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "Z"*64  # invalid hex
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_invalid_sibling_side(tmpdir_path):
    """Sibling side must be either left or right."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [
            {"hash": "b"*64, "side": "middle", "height": 0},
        ],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_invalid_sibling_hash_format(tmpdir_path):
    """Sibling hash must be valid lowercase hex."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [
            {"hash": "g"*64, "side": "left", "height": 0},
        ],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_algorithm_must_be_sha256(tmpdir_path):
    """algorithm must equal sha256."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "algorithm": "sha1",
        "version": 1,
    }))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_version_must_be_one(tmpdir_path):
    """version must equal 1."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "algorithm": "sha256",
        "version": 2,
    }))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_segment_start_alignment(tmpdir_path):
    """segment_start must be a multiple of 1024."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)
    h = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 512,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_tree_height_rule_enforced(tmpdir_path):
    """tree_height must equal log2 of next power-of-two of chunk_count."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*3072)
    leaf_hashes = [sha256_hex(b"A"*1024) for _ in range(3)]

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 3072,
        "leaf_hashes": leaf_hashes,
        "chunk_count": 3,
        "siblings": [],
        "tree_height": 1,  # should be 2
        "root": "0"*64,
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_empty_segment_requires_empty_lists(tmpdir_path):
    """Empty segment must have zero chunk_count and no hashes."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"")

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 0,
        "leaf_hashes": ["0"*64],
        "chunk_count": 0,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_empty_segment_forbids_siblings(tmpdir_path):
    """Empty segment cannot carry siblings or nonzero tree_height."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"")

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 0,
        "leaf_hashes": [],
        "chunk_count": 0,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 0}],
        "tree_height": 1,
        "root": sha256_hex(b""),
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3

# BLOB BOUNDARY VALIDATION

def test_segment_exceeds_file(tmpdir_path):
    """segment_start + segment_length must not exceed blob size."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 4096,
        "leaf_hashes": ["a"*64]*4,
        "chunk_count": 4,
        "siblings": [],
        "tree_height": 2,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_segment_start_beyond_file(tmpdir_path):
    """segment_start beyond blob size must fail."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 5000,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_chunk_count_zero_respects_blob_bounds(tmpdir_path):
    """When chunk_count == 0, segment_start must not exceed blob size."""
    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 2048,
        "segment_length": 0,
        "leaf_hashes": [],
        "chunk_count": 0,
        "siblings": [],
        "tree_height": 0,
        "root": sha256_hex(b""),
    })))

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_output_has_single_trailing_newline(tmpdir_path):
    """All outputs must end with exactly one LF and no extra blank lines."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
    })), encoding="utf-8")

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""

# LEAF HASH VERIFICATION

def test_leaf_mismatch(tmpdir_path):
    """Leaf mismatch must print LEAF_MISMATCH:<index> and exit 4."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    real_hash = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],  # wrong
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": real_hash,
        "algorithm": "sha256",
        "version": 1,
    }))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == "LEAF_MISMATCH:0\n"
    assert err == ""


def test_utf8_json_proof(tmpdir_path):
    """Proof JSON must be readable as UTF-8."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "comment": "Gr\u00fc\u00dfe",
    }), ensure_ascii=False), encoding="utf-8")

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""

# STRICT PADDING

def test_strict_padding_rejects_short_chunk(tmpdir_path):
    """Final chunk shorter than 1024 must fail under strict mode."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*500)

    padded = b"A"*500 + b"\x00"*(1024-500)
    h = sha256_hex(padded)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "algorithm": "sha256",
        "version": 1,
    }))

    code, out, err = run_raw(
        f"python {TOOL} verify-segment --blob {blob} --proof {proof} --strict-chunk-padding"
    )
    assert code == 4
    assert out == "LEAF_MISMATCH:0\n"
    assert err == ""


def test_padding_allowed_without_strict(tmpdir_path):
    """Short final chunk should succeed with deterministic zero padding when not strict."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*500)

    padded = b"A"*500 + b"\x00"*(1024-500)
    h = sha256_hex(padded)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "algorithm": "sha256",
        "version": 1,
    }))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""

# MERKLE TREE HEIGHT VALIDATION

def test_tree_height_mismatch(tmpdir_path):
    """Computed subtree height mismatches must fail verification (exit 4)."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 2,  # wrong
        "root": leaf,
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4


def test_sibling_height_mismatch(tmpdir_path):
    """Sibling height must match current subtree height during folding."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [
            {"hash": "b"*64, "side": "left", "height": 2}
        ],
        "tree_height": 0,
        "root": leaf,
    })))

    code, _, _ = run(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4

# FINAL ROOT CHECK

def test_invalid_final_root(tmpdir_path):
    """If recomputed root != proof['root'], print INVALID and exit 4."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)

    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "1"*64,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == "INVALID\n"
    assert err == ""


def test_exit_codes_restricted(tmpdir_path):
    """Program must never emit exit codes outside {0,2,3,4}."""
    code, _, _ = run_raw(f"python {TOOL} verify-segment --blob /nope --proof /nope")
    assert code in {0, 2, 3, 4}

# SUCCESSFUL VERIFICATION

def test_empty_segment_success(tmpdir_path):
    """Empty segment proof should verify with sha256(b\"\") root."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"")
    empty_root = sha256_hex(b"")

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 0,
        "leaf_hashes": [],
        "chunk_count": 0,
        "siblings": [],
        "tree_height": 0,
        "root": empty_root,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""


def test_success(tmpdir_path):
    """Valid proof must output VERIFIED and exit 0."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""


def test_success_with_odd_leaf_duplication(tmpdir_path):
    """Odd number of leaves must duplicate last node when hashing."""
    blob = tmpdir_path / "blob.bin"
    chunks = [b"A"*1024, b"B"*1024, b"C"*1024]
    blob.write_bytes(b"".join(chunks))

    leaf_hashes = [sha256_hex(c) for c in chunks]
    root_hex, height = merkle_root_hex(leaf_hashes)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": len(chunks)*1024,
        "leaf_hashes": leaf_hashes,
        "chunk_count": len(chunks),
        "siblings": [],
        "tree_height": height,
        "root": root_hex,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0
    assert out == "VERIFIED\n"
    assert err == ""

# BATCH MODE

def test_batch_all_ok(tmpdir_path):
    """Batch mode with all good proofs → ALL VERIFIED + exit 0."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)

    proof1 = tmpdir_path / "p1.json"
    proof2 = tmpdir_path / "p2.json"

    p = {
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
        "algorithm": "sha256",
        "version": 1,
    }
    proof1.write_text(json.dumps(p))
    proof2.write_text(json.dumps(p))

    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([
        {"blob": str(blob), "proof": str(proof1)},
        {"blob": str(blob), "proof": str(proof2)}
    ]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 0
    assert out == "ALL VERIFIED\n"
    assert err == ""


def test_batch_failures_sorted(tmpdir_path):
    """Batch failures must be sorted lexicographically by blob path."""
    blobA = tmpdir_path / "A.bin"
    blobB = tmpdir_path / "B.bin"

    blobA.write_bytes(b"A"*1024)
    blobB.write_bytes(b"A"*1024)

    leaf = sha256_hex(b"A"*1024)

    # Valid proof
    proofA = tmpdir_path / "pA.json"
    proofA.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
        "algorithm": "sha256",
        "version": 1,
    }))

    # Invalid proof
    proofB = tmpdir_path / "pB.json"
    proofB.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "f"*64
    })))

    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([
        {"blob": str(blobA), "proof": str(proofA)},
        {"blob": str(blobB), "proof": str(proofB)},
    ]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 4
    assert out == f"FAILED {blobB} ROOT\n"
    assert err == ""


def test_batch_malformed_input_json(tmpdir_path):
    """Malformed batch JSON must exit 3."""
    batch = tmpdir_path / "batch.json"
    batch.write_text("{not json}")

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_input_not_list(tmpdir_path):
    """Batch input must be a list."""
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps({"blob": "x", "proof": "y"}))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_entry_missing_fields(tmpdir_path):
    """Entries missing blob/proof fields must exit 3."""
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": "only"}]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_requires_absolute_app_paths(tmpdir_path):
    """Batch entries must be absolute /app/ paths."""
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": "relative.bin", "proof": "/app/p.json"}]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_rejects_paths_outside_app(tmpdir_path):
    """Absolute paths must still live under /app/."""
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": "/tmp/blob.bin", "proof": "/tmp/proof.json"}]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_utf8_decode_failure(tmpdir_path):
    """Non-UTF8 batch file must emit BATCH STRUCTURE ERROR and exit 3."""
    batch = tmpdir_path / "batch.json"
    batch.write_bytes(b"\xff\xfe\xfa")
    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 3
    assert out == "BATCH STRUCTURE ERROR\n"
    assert err == ""


def test_batch_reports_io_and_leaf_and_structure(tmpdir_path):
    """Batch mode must surface IO, LEAF, and STRUCTURE reasons with sorting."""
    blob_io = tmpdir_path / "A_io.bin"  # will not be created to trigger IO
    blob_leaf = tmpdir_path / "B_leaf.bin"
    blob_struct = tmpdir_path / "C_struct.bin"

    blob_leaf.write_bytes(b"A"*1024)
    blob_struct.write_bytes(b"A"*1024)

    valid_leaf = sha256_hex(b"A"*1024)

    proof_io = tmpdir_path / "io.json"
    proof_io.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [valid_leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": valid_leaf
    })))

    proof_leaf = tmpdir_path / "leaf.json"
    proof_leaf.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],  # wrong hash to trigger LEAF
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64
    })))

    proof_struct = tmpdir_path / "struct.json"
    proof_struct.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 512,  # wrong length vs chunk_count
        "leaf_hashes": [valid_leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": valid_leaf
    })))

    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([
        {"blob": str(blob_leaf), "proof": str(proof_leaf)},
        {"blob": str(blob_io), "proof": str(proof_io)},
        {"blob": str(blob_struct), "proof": str(proof_struct)},
    ]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 4
    expected = "\n".join([
        f"FAILED {blob_io} IO",
        f"FAILED {blob_leaf} LEAF",
        f"FAILED {blob_struct} STRUCTURE",
    ]) + "\n"
    assert out == expected
    assert err == ""


def test_batch_strict_padding_propagates(tmpdir_path):
    """--strict-chunk-padding should be honored inside batch verification."""
    blob = tmpdir_path / "short.bin"
    blob.write_bytes(b"A"*500)

    padded = b"A"*500 + b"\x00"*(1024-500)
    h = sha256_hex(padded)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": h,
        "algorithm": "sha256",
        "version": 1,
    }))

    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": str(blob), "proof": str(proof)}]))

    code, out, err = run_raw(
        f"python {TOOL} batch-range-verify --input {batch} --strict-chunk-padding"
    )
    assert code == 4
    assert out == f"FAILED {blob} LEAF\n"
    assert err == ""

# EXTENDED POSITIONING & REDUNDANCY


def test_extended_position_rule_height_relation(tmpdir_path):
    """Mismatch in h_subtree_max relation must fail with exit 4."""
    # Two chunks -> subtree height 1; sibling at height 1 should violate relation rule.
    chunks = [b"A"*1024, b"B"*1024]
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"".join(chunks))
    leaves = [sha256_hex(c) for c in chunks]
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 2048,
        "leaf_hashes": leaves,
        "chunk_count": 2,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 1}],
        "tree_height": 1,
        "root": "0"*64,
    })))
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == ""
    assert err == ""


def test_extended_position_alignment(tmpdir_path):
    """Start index must align with subtree+left-sibling rule; misalignment → exit 4."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)
    leaf = sha256_hex(b"A"*1024)
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 1024,  # index 1 -> not divisible by 2 when left sibling present
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 0}],
        "tree_height": 0,
        "root": "0"*64,
    })))
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == ""
    assert err == ""


def test_batch_classifies_extended_position_as_root(tmpdir_path):
    """Extended positioning violations in batch mode must classify as ROOT."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)
    leaf = sha256_hex(b"A"*1024)
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 1024,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 0}],
        "tree_height": 0,
        "root": "0"*64,
    })))
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": str(blob), "proof": str(proof)}]))
    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 4
    assert out == f"FAILED {blob} ROOT\n"
    assert err == ""


def test_redundant_hashing_and_roots_present(tmpdir_path):
    """Tool must expose two hashing paths and two Merkle root implementations."""
    src = read_tool_source()
    assert "mm_hash_chunks" in src
    assert "mm_hash_indexed" in src
    assert "mm_merkle_iter" in src
    assert "mm_merkle_rec" in src


def test_no_dynamic_code_generation(tmpdir_path):
    """exec/eval/compile must not be used to build code dynamically."""
    tree = parse_tool_ast()
    banned = {"exec", "eval", "compile"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in banned:
                pytest.fail("dynamic code generation is banned")


def test_required_helper_signatures(tmpdir_path):
    """Helper methods must use the exact required signatures."""
    tree = parse_tool_ast()
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    assert len(classes) == 1
    methods = {
        n.name: n
        for n in classes[0].body
        if isinstance(n, ast.FunctionDef)
    }

    def assert_signature(name, expected_args):
        assert name in methods, f"missing {name}"
        fn = methods[name]
        args = [a.arg for a in fn.args.args]
        assert args == expected_args, f"{name} args {args} != {expected_args}"
        assert fn.args.vararg is None
        assert not fn.args.kwonlyargs
        assert fn.args.kwarg is None

    assert_signature("mm_hash_chunks", ["segment_bytes", "chunk_size"])
    assert_signature("mm_hash_indexed", ["segment_bytes", "index", "chunk_size"])
    assert_signature("mm_merkle_iter", ["leaf_hexes"])
    assert_signature("mm_merkle_rec", ["leaf_hexes"])


def test_redundant_path_mismatch_causes_structure(tmpdir_path):
    """
    Forcing divergence between redundant hash/root paths must produce a STRUCTURE
    failure (exit 3) rather than LEAF/ROOT.
    """
    def replace_method(src, name, replacement_lines):
        tree = ast.parse(src)
        target = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == name:
                target = node
                break
        assert target is not None, f"missing {name}"
        lines = src.splitlines()
        start = target.lineno - 1
        end = target.end_lineno
        indent = " " * target.col_offset
        while start > 0 and lines[start - 1].lstrip().startswith("@") and lines[start - 1].startswith(indent):
            start -= 1
        body = [indent + line for line in replacement_lines]
        new_lines = lines[:start] + body + lines[end:]
        return "\n".join(new_lines) + "\n"

    src = read_tool_source()
    repl_hash_indexed = [
        "@staticmethod",
        "def mm_hash_indexed(segment_bytes, index, chunk_size):",
        "    return \"0\"*64",
    ]
    repl_merkle_rec = [
        "@staticmethod",
        "def mm_merkle_rec(leaf_hexes):",
        "    return \"0\"*64, 99",
    ]
    src = replace_method(src, "mm_hash_indexed", repl_hash_indexed)
    src = replace_method(src, "mm_merkle_rec", repl_merkle_rec)

    mutated_tool = tmpdir_path / "tool_mutated.py"
    mutated_tool.write_text(src)

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
    })))

    code, out, err = run_raw(f"python {mutated_tool} verify-segment --blob {blob} --proof {proof}")
    assert code == 3
    assert out == ""
    assert err == ""


def test_batch_priority_structure_over_io(tmpdir_path):
    """Structural issues must outrank IO when both are possible in batch mode."""
    missing_blob = tmpdir_path / "missing.bin"
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": -1,  # structural violation
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": str(missing_blob), "proof": str(proof)}]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 4
    assert out == f"FAILED {missing_blob} STRUCTURE\n"
    assert err == ""


def test_batch_io_classification(tmpdir_path):
    """Missing blob paths must classify as IO failures in batch mode."""
    missing_blob = tmpdir_path / "missing.bin"
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": ["0"*64],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": "0"*64,
    })))
    batch = tmpdir_path / "batch.json"
    batch.write_text(json.dumps([{"blob": str(missing_blob), "proof": str(proof)}]))

    code, out, err = run_raw(f"python {TOOL} batch-range-verify --input {batch}")
    assert code == 4
    assert out == f"FAILED {missing_blob} IO\n"
    assert err == ""


def test_prevalidation_blocks_obviously_invalid_json(tmpdir_path):
    """Tool must treat clearly invalid JSON as structural without depending on json.loads."""
    proof = tmpdir_path / "bad.json"
    # No opening brace, illegal character at start: json.loads would throw.
    proof.write_text("<<<not-json>>>")

    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A" * 1024)

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3
    assert out == ""
    assert err == ""


def test_no_nested_functions(tmpdir_path):
    """Ensure no nested function definitions exist inside any method."""
    tree = parse_tool_ast()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # Check its body for nested defs
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.FunctionDef):
                    pytest.fail("Nested function definitions are forbidden.")


def test_cc1_tree_height_mismatch_outputs_INVALID(tmpdir_path):
    """For chunk_count=1, tree-height mismatch must print INVALID."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A" * 1024)
    leaf = sha256_hex(b"A" * 1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 2,  # mismatch expected
        "root": leaf,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == "INVALID\n"
    assert err == ""


def test_position_index_must_be_within_tree_height_bounds(tmpdir_path):
    """
    chunk_index_start must be < 2^tree_height, otherwise exit 4 with no output.
    """
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A" * 1024)

    leaf = sha256_hex(b"A" * 1024)

    proof = tmpdir_path / "p.json"
    # tree_height=0 → 2^0 = 1 → only index=0 valid
    # segment_start=1024 → index=1 → invalid
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 1024,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == ""
    assert err == ""


def test_prevalidation_allows_valid_but_complex_json(tmpdir_path):
    """Prevalidation must not reject valid JSON that contains nested structures."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [leaf],
        "chunk_count": 1,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 0}],
        "tree_height": 0,
        "root": leaf,
        "algorithm": "sha256",
        "version": 1,
        "comment": {"nested": ["ok", {"deep": "value"}]}
    }))

    # Should pass structural and reach positioning rules → exit 4 (due to sibling).
    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4


def test_sibling_object_no_extra_keys(tmpdir_path):
    """Sibling objects must not contain keys beyond hash/side/height."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [{
            "hash": "0"*64,
            "side": "left",
            "height": 0,
            "extra": "nope"
        }],
        "tree_height": 0,
        "root": h,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3


def test_position_index_end_must_be_within_bounds(tmpdir_path):
    """chunk_index_end must also satisfy < 2^tree_height."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)

    leaf = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "p.json"
    # 2 chunks → index_start=0, index_end=1 → invalid because tree_height=0 → bound=1
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 2048,
        "leaf_hashes": [leaf, leaf],
        "chunk_count": 2,
        "siblings": [],
        "tree_height": 0,
        "root": leaf,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == ""
    assert err == ""


def test_extended_positioning_sibling_heights_must_start_above_subtree(tmpdir_path):
    """Sibling heights must begin at subtree_height+1."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*2048)
    leaves = [sha256_hex(b"A"*1024), sha256_hex(b"A"*1024)]

    # subtree_height=1 → siblings must start at >=2, but we give height=3 skipping 2
    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 2048,
        "leaf_hashes": leaves,
        "chunk_count": 2,
        "siblings": [{"hash": "0"*64, "side": "left", "height": 3}],
        "tree_height": 1,
        "root": "0"*64,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 4
    assert out == ""
    assert err == ""


def test_redundant_hashing_must_match_real_values(tmpdir_path):
    """Redundant hashing must exactly match sequential slicing logic."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1536)  # 1.5 chunks → padded final chunk

    chunk1 = b"A"*1024
    chunk2 = b"A"*512 + b"\x00"*512
    leaf1 = sha256_hex(chunk1)
    leaf2 = sha256_hex(chunk2)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 2048,
        "leaf_hashes": [leaf1, leaf2],
        "chunk_count": 2,
        "siblings": [],
        "tree_height": 1,
        "root": merkle_root_hex([leaf1, leaf2])[0],
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0


def test_merkle_iter_and_rec_agree_on_valid_input(tmpdir_path):
    """Both Merkle implementations must agree on root and height."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*3072)

    leaves = [sha256_hex(b"A"*1024) for _ in range(3)]
    root_hex, height = merkle_root_hex(leaves)

    proof = tmpdir_path / "p.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 3072,
        "leaf_hashes": leaves,
        "chunk_count": 3,
        "siblings": [],
        "tree_height": height,
        "root": root_hex,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 0


def test_invalid_sibling_side_type(tmpdir_path):
    """Sibling side must be a string 'left' or 'right'."""
    blob = tmpdir_path / "blob.bin"
    blob.write_bytes(b"A"*1024)
    h = sha256_hex(b"A"*1024)

    proof = tmpdir_path / "bad.json"
    proof.write_text(json.dumps(with_required_fields({
        "segment_start": 0,
        "segment_length": 1024,
        "leaf_hashes": [h],
        "chunk_count": 1,
        "siblings": [{"hash": "0"*64, "side": 123, "height": 0}],  # invalid type
        "tree_height": 0,
        "root": h,
    })))

    code, out, err = run_raw(f"python {TOOL} verify-segment --blob {blob} --proof {proof}")
    assert code == 3
