#!/usr/bin/env python3
"""Cryptographic Hash Chain Validator.

Validates hash chain integrity, detects corrupted blocks, identifies missing sequences,
and reconstructs the longest valid chain from genesis block.
"""

import hashlib
import json
from pathlib import Path
from typing import Any


def hex_encode(s: str) -> str:
    """Convert string to hexadecimal representation."""
    return s.encode("utf-8").hex()


def calculate_hash(payload: str, previous_hash: str) -> str:
    """Calculate block hash: SHA256(hex(payload) + previous_hash)."""
    payload_hex = hex_encode(payload)
    combined = payload_hex + previous_hash
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


Block = dict[str, Any]


def validate_genesis(genesis: Block) -> tuple[bool, str | None]:
    """Validate genesis block."""
    if genesis.get("sequence") != 0:
        return False, "Genesis must have sequence 0"

    if genesis.get("previous_hash") != "0" * 64:
        return False, "Genesis previous_hash must be all zeros"

    expected_hash = calculate_hash(genesis["payload"], genesis["previous_hash"])
    if genesis.get("block_hash") != expected_hash:
        return (
            False,
            f"Genesis hash mismatch: expected {expected_hash}, got {genesis.get('block_hash')}",
        )

    return True, None


def expected_block_hash(block: Block) -> str:
    """Calculate the hash a block should contain."""
    return calculate_hash(block["payload"], block["previous_hash"])


def validate_block(block: Block, previous_hash: str) -> bool:
    """Validate a block against previous hash.

    A valid chain block must both point to the current chain tip and contain the
    hash implied by its own payload and previous_hash.
    """
    if block.get("previous_hash") != previous_hash:
        return False
    return block.get("block_hash") == expected_block_hash(block)


def main():
    """Main validation logic."""
    data_dir = Path("/app/data")
    output_dir = Path("/app/output")
    output_dir.mkdir(exist_ok=True)

    # Load genesis block
    with open(data_dir / "genesis_block.json") as f:
        genesis = json.load(f)

    # Validate genesis
    genesis_valid, genesis_error = validate_genesis(genesis)
    if not genesis_valid:
        raise ValueError(f"Genesis block invalid: {genesis_error}")

    # Load all blocks
    with open(data_dir / "chain_blocks.json") as f:
        all_blocks = json.load(f)

    # Sort blocks by sequence
    all_blocks.sort(key=lambda b: b.get("sequence", -1))

    # Build block lookup by sequence and detect hash-corrupted records globally.
    blocks_by_seq: dict[int, list[Block]] = {}
    corrupted_blocks: list[Block] = []
    for block in all_blocks:
        seq = block.get("sequence", -1)
        if seq >= 0:
            if seq not in blocks_by_seq:
                blocks_by_seq[seq] = []
            blocks_by_seq[seq].append(block)

        expected_hash = expected_block_hash(block)
        if block.get("block_hash") != expected_hash:
            corrupted_blocks.append(
                {
                    "block_id": block.get("block_id"),
                    "sequence": seq,
                    "expected_hash": expected_hash,
                    "actual_hash": block.get("block_hash", "missing"),
                }
            )

    # Track validation results.
    valid_chain: list[Block] = [genesis]
    current_hash = genesis["block_hash"]
    max_sequence = max(blocks_by_seq.keys()) if blocks_by_seq else 0
    missing_sequences = [
        seq for seq in range(1, max_sequence + 1) if seq not in blocks_by_seq
    ]

    # Process blocks in sequence order
    for seq in range(1, max_sequence + 1):
        if seq not in blocks_by_seq:
            break

        # Try to find valid block at this sequence
        for block in blocks_by_seq[seq]:
            if validate_block(block, current_hash):
                valid_chain.append(block)
                current_hash = block["block_hash"]
                break
        else:
            break

    # Check for canary block
    canary_present = False
    canary_sequence = None
    for block in valid_chain:
        if "CRYPTO_CHAIN_VALIDATOR_X9K4M2" in block.get("payload", ""):
            canary_present = True
            canary_sequence = block.get("sequence")
            break

    # Write valid chain
    with open(output_dir / "valid_chain.jsonl", "w") as f:
        for block in valid_chain:
            f.write(json.dumps(block) + "\n")

    # Write validation report
    report = {
        "total_blocks_processed": len(all_blocks) + 1,  # +1 for genesis
        "valid_blocks_count": len(valid_chain),
        "corrupted_blocks": corrupted_blocks,
        "missing_sequences": sorted(missing_sequences),
        "longest_valid_chain_length": len(valid_chain),
        "chain_integrity": (
            "complete"
            if not missing_sequences
            and not corrupted_blocks
            and len(valid_chain) == max_sequence + 1
            else "partial"
        ),
        "genesis_valid": genesis_valid,
        "canary_block_present": canary_present,
        "canary_block_sequence": canary_sequence,
    }

    with open(output_dir / "validation_report.json", "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
