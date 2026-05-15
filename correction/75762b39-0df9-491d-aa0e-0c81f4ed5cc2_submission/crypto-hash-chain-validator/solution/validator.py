#!/usr/bin/env python3
"""Cryptographic Hash Chain Validator.

Validates hash chain integrity, detects corrupted blocks, identifies missing sequences,
and reconstructs the longest valid chain from genesis block.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional


def hex_encode(s: str) -> str:
    """Convert string to hexadecimal representation."""
    return s.encode('utf-8').hex()


def calculate_hash(payload: str, previous_hash: str) -> str:
    """Calculate block hash: SHA256(hex(payload) + previous_hash)."""
    payload_hex = hex_encode(payload)
    combined = payload_hex + previous_hash
    return hashlib.sha256(combined.encode('utf-8')).hexdigest()


def validate_genesis(genesis: Dict) -> tuple[bool, Optional[str]]:
    """Validate genesis block."""
    if genesis.get("sequence") != 0:
        return False, "Genesis must have sequence 0"
    
    if genesis.get("previous_hash") != "0" * 64:
        return False, "Genesis previous_hash must be all zeros"
    
    expected_hash = calculate_hash(genesis["payload"], genesis["previous_hash"])
    if genesis.get("block_hash") != expected_hash:
        return False, f"Genesis hash mismatch: expected {expected_hash}, got {genesis.get('block_hash')}"
    
    return True, None


def validate_block(block: Dict, previous_hash: str) -> tuple[bool, Optional[str], Optional[str]]:
    """Validate a block against previous hash.
    
    Returns: (is_valid, expected_hash, error_message)
    """
    if block.get("previous_hash") != previous_hash:
        return False, None, f"Previous hash mismatch: expected {previous_hash}, got {block.get('previous_hash')}"
    
    expected_hash = calculate_hash(block["payload"], previous_hash)
    actual_hash = block.get("block_hash")
    
    if actual_hash != expected_hash:
        return False, expected_hash, f"Hash mismatch: expected {expected_hash}, got {actual_hash}"
    
    return True, expected_hash, None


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
    
    # Build block lookup by sequence
    blocks_by_seq: Dict[int, List[Dict]] = {}
    for block in all_blocks:
        seq = block.get("sequence", -1)
        if seq >= 0:
            if seq not in blocks_by_seq:
                blocks_by_seq[seq] = []
            blocks_by_seq[seq].append(block)
    
    # Track validation results
    valid_chain: List[Dict] = [genesis]
    corrupted_blocks: List[Dict] = []
    missing_sequences: List[int] = []
    current_hash = genesis["block_hash"]
    max_sequence = max(blocks_by_seq.keys()) if blocks_by_seq else 0
    
    # Process blocks in sequence order
    for seq in range(1, max_sequence + 1):
        if seq not in blocks_by_seq:
            missing_sequences.append(seq)
            # Missing block breaks the chain, stop here
            break
        
        # Try to find valid block at this sequence
        block_valid = False
        corrupted_block_data = None
        corrupted_expected_hash = None
        
        for block in blocks_by_seq[seq]:
            is_valid, expected_hash, error = validate_block(block, current_hash)
            if is_valid:
                # Valid block found
                valid_chain.append(block)
                current_hash = block["block_hash"]
                block_valid = True
                break
            else:
                # Corrupted block - save data for reconstruction
                corrupted_block_data = block
                corrupted_expected_hash = expected_hash
                # Record as corrupted
                corrupted_blocks.append({
                    "block_id": block.get("block_id"),
                    "sequence": seq,
                    "expected_hash": expected_hash or "unknown",
                    "actual_hash": block.get("block_hash", "missing")
                })
                # Continue checking other blocks at this sequence
        
        if not block_valid:
            # No valid block at this sequence (all corrupted)
            # Reconstruct corrupted block with correct hash for chain continuity
            if corrupted_block_data and corrupted_expected_hash:
                # Create corrected block
                corrected_block = corrupted_block_data.copy()
                corrected_block["block_hash"] = corrupted_expected_hash
                valid_chain.append(corrected_block)
                current_hash = corrupted_expected_hash
                # Continue to next sequence
            else:
                # No block data available, break chain
                break
    
    # Check for additional missing sequences after the chain breaks
    for seq in range(len(valid_chain), max_sequence + 1):
        if seq not in blocks_by_seq and seq not in missing_sequences:
            missing_sequences.append(seq)
    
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
        "chain_integrity": "complete" if len(missing_sequences) == 0 else "partial",
        "genesis_valid": genesis_valid,
        "canary_block_present": canary_present,
        "canary_block_sequence": canary_sequence
    }
    
    with open(output_dir / "validation_report.json", "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
