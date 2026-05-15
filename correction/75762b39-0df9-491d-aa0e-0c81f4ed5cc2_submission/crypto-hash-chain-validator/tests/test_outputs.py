"""Tests for cryptographic hash chain validator.

This test suite verifies that the agent correctly validates hash chain integrity,
detects corrupted blocks, identifies missing sequences, and reconstructs the longest
valid chain from genesis block.
"""

from pathlib import Path
import json
import hashlib

# Anti-cheating canary string
CANARY_STRING = "CRYPTO_CHAIN_VALIDATOR_X9K4M2"


def hex_encode(s):
    """Convert string to hexadecimal representation."""
    return s.encode('utf-8').hex()


def calculate_hash(payload, previous_hash):
    """Calculate block hash: SHA256(hex(payload) + previous_hash)."""
    payload_hex = hex_encode(payload)
    combined = payload_hex + previous_hash
    return hashlib.sha256(combined.encode('utf-8')).hexdigest()


def test_validator_script_exists():
    """Verify that the agent created validator.py script (not pre-existing in image)."""
    validator_path = Path("/app/validator.py")
    assert validator_path.exists(), \
        "validator.py must be created by the agent at /app/validator.py - it is not in the Docker image"
    assert validator_path.is_file(), "validator.py must be a file"
    
    # Verify it's not empty and has reasonable size (at least 100 bytes)
    size = validator_path.stat().st_size
    assert size > 100, f"validator.py must not be empty or too small (got {size} bytes)"
    
    # Verify it contains Python code (basic check)
    with open(validator_path, 'r', encoding='utf-8') as f:
        content = f.read()
        assert 'def ' in content or 'import ' in content, \
            "validator.py must contain Python code (functions or imports)"


def test_output_files_exist():
    """Verify that both required output files were created."""
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    report_path = Path("/app/output/validation_report.json")
    
    assert valid_chain_path.exists(), "valid_chain.jsonl does not exist"
    assert report_path.exists(), "validation_report.json does not exist"


def test_validation_report_is_valid_json():
    """Verify that validation_report.json contains valid JSON."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        data = json.load(f)
    assert isinstance(data, dict), "Report must be a JSON object"


def test_validation_report_schema():
    """Verify that validation_report.json has all required fields."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    required_fields = [
        "total_blocks_processed",
        "valid_blocks_count",
        "corrupted_blocks",
        "missing_sequences",
        "longest_valid_chain_length",
        "chain_integrity",
        "genesis_valid",
        "canary_block_present",
        "canary_block_sequence"
    ]
    
    for field in required_fields:
        assert field in report, f"Missing required field: {field}"
    
    assert isinstance(report["total_blocks_processed"], int)
    assert isinstance(report["valid_blocks_count"], int)
    assert isinstance(report["corrupted_blocks"], list)
    assert isinstance(report["missing_sequences"], list)
    assert isinstance(report["longest_valid_chain_length"], int)
    assert isinstance(report["genesis_valid"], bool)
    assert isinstance(report["canary_block_present"], bool)


def test_genesis_block_validated():
    """Verify that genesis block validation is correct."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    assert report["genesis_valid"] is True, "Genesis block must be valid"


def test_valid_chain_starts_with_genesis():
    """Verify that valid_chain.jsonl starts with genesis block."""
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    with open(valid_chain_path) as f:
        first_line = f.readline().strip()
    
    first_block = json.loads(first_line)
    assert first_block["sequence"] == 0, "First block must be genesis (sequence 0)"
    assert first_block["block_id"] == "GENESIS", "First block must be GENESIS"


def test_valid_chain_has_consecutive_sequences():
    """Verify that valid chain has consecutive sequence numbers."""
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    sequences = []
    
    with open(valid_chain_path) as f:
        for line in f:
            if line.strip():
                block = json.loads(line.strip())
                sequences.append(block["sequence"])
    
    # Sequences must be consecutive starting from 0
    for i, seq in enumerate(sequences):
        assert seq == i, f"Sequence numbers must be consecutive: expected {i}, got {seq}"


def test_valid_chain_hash_integrity():
    """Verify that all blocks in valid chain have correct hash links."""
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    previous_hash = "0" * 64  # Genesis previous hash
    
    with open(valid_chain_path) as f:
        for line in f:
            if line.strip():
                block = json.loads(line.strip())
                
                # Verify previous_hash matches
                assert block["previous_hash"] == previous_hash, \
                    f"Block {block['block_id']} previous_hash mismatch"
                
                # Verify block_hash is correct (this validates the validator computed hashes correctly)
                expected_hash = calculate_hash(block["payload"], block["previous_hash"])
                assert block["block_hash"] == expected_hash, \
                    f"Block {block['block_id']} hash mismatch: expected {expected_hash}, got {block['block_hash']}"
                
                previous_hash = block["block_hash"]


def test_validator_actually_ran():
    """Verify that validator.py was executed and produced correct results."""
    # This test ensures the agent didn't just copy solution files
    # Check that the output matches what validator.py should produce
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    # Verify the validator actually computed values (not just hardcoded)
    # Check that total_blocks_processed matches expected (genesis + chain blocks)
    assert report["total_blocks_processed"] >= 20, \
        f"Total blocks processed must be at least 20, got {report['total_blocks_processed']}"
    
    # Verify corrupted blocks were detected (requires actual hash computation)
    assert len(report["corrupted_blocks"]) > 0, \
        "Must detect at least one corrupted block (requires hash validation)"
    
    # Verify missing sequences were detected (requires sequence analysis)
    assert len(report["missing_sequences"]) > 0, \
        "Must detect at least one missing sequence (requires sequence analysis)"
    
    # Verify canary block was found (requires payload inspection)
    assert report["canary_block_present"] is True, \
        "Must detect canary block (requires payload inspection)"
    
    # Verify chain length matches actual output (ensures validator ran)
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    actual_chain_length = sum(1 for line in open(valid_chain_path) if line.strip())
    assert report["longest_valid_chain_length"] == actual_chain_length, \
        f"Reported chain length {report['longest_valid_chain_length']} must match actual output {actual_chain_length}"


def test_corrupted_blocks_detected():
    """Verify that corrupted blocks are identified in the report."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    # Should detect at least some corrupted blocks
    assert len(report["corrupted_blocks"]) > 0, "Should detect corrupted blocks"
    
    # Each corrupted block should have required fields
    for corrupted in report["corrupted_blocks"]:
        assert "block_id" in corrupted
        assert "sequence" in corrupted
        assert "expected_hash" in corrupted
        assert "actual_hash" in corrupted


def test_missing_sequences_reported():
    """Verify that missing sequence numbers are reported."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    # Should detect some missing sequences
    assert len(report["missing_sequences"]) > 0, "Should detect missing sequences"
    assert all(isinstance(seq, int) for seq in report["missing_sequences"])


def test_canary_block_present():
    """Verify that canary block is detected and included in valid chain."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    assert report["canary_block_present"] is True, "Canary block must be present"
    assert report["canary_block_sequence"] == 13, "Canary block must be at sequence 13"
    
    # Verify canary block is in valid chain
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    canary_found = False
    
    with open(valid_chain_path) as f:
        for line in f:
            if line.strip():
                block = json.loads(line.strip())
                if CANARY_STRING in block.get("payload", ""):
                    canary_found = True
                    assert block["sequence"] == 13, "Canary block must be at sequence 13"
    
    assert canary_found, "Canary block must be in valid chain"


def test_chain_length_matches_output():
    """Verify that longest_valid_chain_length matches actual output."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    actual_count = 0
    
    with open(valid_chain_path) as f:
        for line in f:
            if line.strip():
                actual_count += 1
    
    assert report["longest_valid_chain_length"] == actual_count, \
        f"Reported chain length {report['longest_valid_chain_length']} doesn't match output {actual_count}"


def test_valid_blocks_count_accurate():
    """Verify that valid_blocks_count matches the actual valid chain length."""
    report_path = Path("/app/output/validation_report.json")
    with open(report_path) as f:
        report = json.load(f)
    
    valid_chain_path = Path("/app/output/valid_chain.jsonl")
    actual_count = 0
    
    with open(valid_chain_path) as f:
        for line in f:
            if line.strip():
                actual_count += 1
    
    assert report["valid_blocks_count"] == actual_count, \
        f"Reported valid blocks {report['valid_blocks_count']} doesn't match output {actual_count}"

