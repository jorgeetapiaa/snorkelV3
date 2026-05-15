# Cryptographic Hash Chain Validator

## Background

You're working with a distributed system that uses cryptographic hash chains to maintain data integrity and verify event sequences. A hash chain is a sequence where each block contains:
- Data payload
- Previous block's hash (linking to the previous block)
- Current block's hash (hash of payload + previous_hash)

The system has experienced network partitions and some blocks may be missing or corrupted. Your task is to validate and reconstruct the hash chain.

## The Problem

You have received hash chain data from multiple sources, but:
1. Some blocks are missing (gaps in the chain)
2. Some blocks may have corrupted hashes
3. Blocks may arrive out of order
4. You need to identify the longest valid chain
5. You must detect and report any integrity violations

## Your Task

**You must create the file `/app/validator.py` from scratch.** This file is NOT provided in the Docker image - you must implement it.

Implement a hash chain validator in `/app/validator.py` that:

1. **Reads chain data** from `/app/data/`:
   - `chain_blocks.json` - Contains all available blocks (may have gaps/corruption)
   - `genesis_block.json` - The first block in the chain (known good)

2. **Validates hash chain integrity**:
   - Each block's hash must match: `SHA256(payload + previous_hash)`
   - Chain must link back to genesis block
   - Detect any hash mismatches or broken links

3. **Reconstructs the longest valid chain**:
   - Handle missing blocks (gaps in sequence)
   - Identify corrupted blocks (hash doesn't match)
   - Build longest continuous valid chain from genesis

4. **Handles out-of-order blocks**:
   - Blocks may not be in sequence order
   - Must sort and validate in correct order

5. **Generates validation report**:
   - Total blocks processed
   - Valid blocks count
   - Corrupted blocks (with block IDs)
   - Missing block sequence numbers
   - Longest valid chain length
   - Chain integrity status

6. **Outputs**:
   - `/app/output/valid_chain.jsonl` - Validated chain in sequence order (one JSON object per line)
   - `/app/output/validation_report.json` - Detailed validation results

## Block Format

Each block in `chain_blocks.json` is a JSON object:
```json
{
  "block_id": "BLK_001",
  "sequence": 1,
  "payload": "Transaction data here",
  "previous_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "block_hash": "a1b2c3d4e5f6..."
}
```

Genesis block format:
```json
{
  "block_id": "GENESIS",
  "sequence": 0,
  "payload": "Genesis block data",
  "previous_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "block_hash": "genesis_hash_here"
}
```

## Hash Calculation

Block hash is calculated as:
```
block_hash = SHA256(hex(payload) + previous_hash)
```

Where:
- `hex(payload)` converts payload string to hexadecimal representation
- `previous_hash` is the 64-character hexadecimal hash from previous block
- Result is 64-character hexadecimal string (lowercase)

## Validation Rules

1. **Genesis block validation**:
   - Must have `sequence: 0`
   - `previous_hash` must be all zeros: `0000...0000` (64 zeros)
   - Hash must match calculated value from genesis data

2. **Subsequent blocks**:
   - `previous_hash` must match the `block_hash` of the previous block in sequence
   - `block_hash` must match: `SHA256(hex(payload) + previous_hash)`
   - Sequence numbers must be consecutive (no gaps in valid chain)

3. **Missing blocks**:
   - If sequence N exists but N-1 is missing, block N is invalid (broken chain)
   - Report all missing sequence numbers

4. **Corrupted blocks**:
   - If hash doesn't match calculation, block is corrupted
   - Report block_id and expected vs actual hash

## Output Format

### valid_chain.jsonl
Each line is a JSON object representing a valid block in sequence order:
```json
{"block_id": "GENESIS", "sequence": 0, "payload": "...", "previous_hash": "0000...", "block_hash": "..."}
{"block_id": "BLK_001", "sequence": 1, "payload": "...", "previous_hash": "...", "block_hash": "..."}
```

### validation_report.json
```json
{
  "total_blocks_processed": 25,
  "valid_blocks_count": 18,
  "corrupted_blocks": [
    {"block_id": "BLK_007", "sequence": 7, "expected_hash": "abc...", "actual_hash": "def..."}
  ],
  "missing_sequences": [3, 5, 12, 15],
  "longest_valid_chain_length": 18,
  "chain_integrity": "partial",
  "genesis_valid": true,
  "canary_block_present": true,
  "canary_block_sequence": 13
}
```

## Test Data Characteristics

The test data includes:
- **25 total blocks** (including genesis)
- **4 missing blocks** (gaps in sequence)
- **3 corrupted blocks** (hash mismatches)
- **Canary block**: Sequence 13 with payload containing `CRYPTO_CHAIN_VALIDATOR_X9K4M2`
  - After validation, this block must appear in valid_chain.jsonl
  - Must be at sequence position 13 in the output

## Success Criteria

Your implementation must:
1. Correctly validate genesis block
2. Detect all hash mismatches (corrupted blocks)
3. Identify all missing sequence numbers
4. Reconstruct longest valid continuous chain
5. Output valid chain in correct sequence order
6. Handle out-of-order input blocks
7. Calculate hashes correctly using SHA256

## Important Notes

- Hash function: Use SHA256 (available in Python's `hashlib`)
- Hash format: 64-character hexadecimal (lowercase)
- Sequence numbers start at 0 (genesis) and increment by 1
- Missing blocks break the chain - cannot validate blocks after a gap
- Corrupted blocks are excluded from valid chain
- Blocks may arrive in any order - you must sort by sequence
- Genesis block is always provided and must be validated first

## Edge Cases

- Multiple blocks with same sequence (use first valid one, report duplicates)
- Blocks with sequence before genesis (invalid, report as error)
- Empty payload strings (valid, hash with empty hex string)
- Very long payloads (handle efficiently)

## Hints

1. Start by validating genesis block
2. Sort all blocks by sequence number
3. For each block, verify previous_hash matches previous block's hash
4. Calculate expected hash and compare with block_hash
5. Build valid chain incrementally, stopping at first invalid block
6. Track missing sequences by checking for gaps
7. Use hashlib.sha256() for hash calculations

