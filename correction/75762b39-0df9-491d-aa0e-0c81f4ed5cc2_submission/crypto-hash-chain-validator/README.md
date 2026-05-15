## Test Failed: Behavior In Tests

Test description: Whether all behavior described in the task instruction is checked in the test script

## Reason for failure

The instruction explicitly designates 'Handles out-of-order blocks' as one of five core implementation requirements (Section 4): 'Blocks may not be in sequence order — Must sort and validate in correct order.' However, the blocks in chain_blocks.json are already in ascending sequence order (BLK_001–BLK_015 contiguously, then BLK_017, BLK_019, BLK_021, BLK_023–BLK_025 — all sorted). No test exercises or verifies out-of-order handling, meaning an implementation that never sorts blocks would pass all tests. Additionally, the instruction states '25 total blocks (including genesis)' and '4 missing blocks / 3 corrupted blocks', but the tests only assert loose inequalities (>= 20, > 0) rather than exact values, so implementations with different counts would also pass.
