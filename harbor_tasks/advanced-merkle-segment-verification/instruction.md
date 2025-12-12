You need to implement a deterministic CLI tool that verifies Merkle proofs for byte-range segments within binary blobs. The tool must operate with strict structural rules, redundant hashing paths, and two separate Merkle implementations. It must always behave predictably and follow exact CLI, JSON, I/O, and error-handling specifications.
The working directory is always /app.

## FILE & CLASS REQUIREMENTS

- You need to create /app/merkle_membership_tool.py and entire program must exist in exactly this file only.
- The file must contain exactly one top-level class:
  MerkleMembershipTool

- All logic for both subcommands must be implemented via @staticmethod methods
  defined directly on MerkleMembershipTool.
- You MUST NOT define any other functions anywhere in the file:

  - no top-level `def`
  - no nested `def` inside methods
  - no lambdas
    If you need a helper, create another @staticmethod on the class and call it.

- All method names must begin with the prefix mm_.

- No tabs anywhere in the file.
- Only absolute imports using `import sys/json/hashlib/os` are allowed; no
  `from x import y` statements.

## ALLOWED PYTHON FEATURES

- Allowed imports (and no others):
  import sys
  import json
  import hashlib
  import os
- Forbidden features:
  argparse, optparse, getopt
  try/except
  with-statements
  any list/dict/set comprehension
  any generator expression
  any lambda
  randomness
  time/date/locale sources
  environment variables
  filesystem ordering assumptions
  dynamic code generation (exec, eval, compile, etc.)
- All text output must end with exactly one LF and must go to stdout.
- stderr must not be used.

## JSON HANDLING RULES:

Malformed JSON must never crash the tool, print a traceback, or write anything
to stderr. Since `try/except` is forbidden, you MUST ensure that malformed JSON
does not cause an uncaught exception in the main process.

### Required behavior

1) Single-proof mode (`verify-segment`)

- Proof file is empty OR not valid UTF-8 OR not valid JSON OR not a JSON object:
  - Produce no output
  - Exit code = 3

2) Batch mode (`batch-range-verify`) — the batch file itself

- Batch file is empty OR not valid UTF-8 OR not valid JSON OR not a JSON list OR
  fails the batch schema rules:
  - Print exactly:
    `BATCH STRUCTURE ERROR`
  - Exit code = 3

3) Batch mode — per-entry proof JSON

- If a per-entry proof file cannot be decoded as UTF-8 or parsed as JSON, or
  fails proof schema validation:
  - Classify that entry as `FAILED <blob> STRUCTURE`
  - Continue processing other entries

### How to implement this without try/except (mandatory technique)

Because you cannot catch `json.loads` exceptions, you MUST validate JSON
parseability using an approach that cannot surface exceptions in the parent
process. A compliant approach (used by the reference solution) is:

1. Read the file as bytes.
2. Validate UTF-8 manually (no `try/except` on decode).
   - If invalid UTF-8: treat as STRUCTURE per the rules above.
3. To validate that `json.loads(text)` will not throw:
   - `os.fork()` a child process.
   - In the child:
     - redirect fd 2 (stderr) to `/dev/null` (to avoid tracebacks leaking)
     - call `json.loads(text)`
     - exit 0 on success; exit non-zero on failure
   - In the parent:
     - if the child failed: treat as STRUCTURE per the rules above
     - if the child succeeded: call `json.loads(text)` in the parent (it is now
       guaranteed to succeed on the same input, deterministically).

Prechecks like “first non-whitespace character is `{`/`[`” are allowed as an
optimization, but MUST NOT reject valid JSON with nested structures (tests
include valid proofs whose `comment` value is a nested object).

## FILE ERROR CLASSIFICATION:

# Proof file errors are STRUCTURE
  - Any error while reading or interpreting a proof file (UTF-8 decode failure, JSON errors, missing fields, invalid schema) is classified as STRUCTURE.

# Blob file errors are IO
- Any error while opening or reading a blob file is classified as IO.

# Modes:
# Single-proof mode
  - STRUCTURE → exit 3, no output
  - IO → exit 3, no output

(Tests treat missing blob in single proof as exit 3)

# Batch mode:
- STRUCTURE →
    FAILED <blob> STRUCTURE

- IO →
    FAILED <blob> IO

Sorting rules stay the same.

## REQUIRED STATICMETHOD HELPERS

The class must define and use these helpers:

- mm_hash_chunks(segment_bytes, chunk_size):
  Computes leaf hashes by sequential slicing.
- mm_hash_indexed(segment_bytes, index, chunk_size):
  Computes a single chunk's leaf hash by indexed extraction.
- mm_merkle_iter(leaf_hexes):
  Computes the Merkle root iteratively, bottom-up, returning (root_hex, height).
  At every level, if there is an odd number of nodes, duplicate the last node
  before hashing pairs. This must use exactly the same leaf pairing and
  duplication rule as mm_merkle_rec.
- mm_merkle_rec(leaf_hexes):
  Computes Merkle root recursively with duplication of the last odd node at
  every level, returning (root_hex, height).

If results from the redundant hash methods disagree, or if the two Merkle
computations disagree, this must be treated as a STRUCTURE error.

## CLI COMMANDS

The tool must implement exactly two subcommands:

1. verify-segment
2. batch-range-verify
   All CLI parsing must be fully manual. Any deviation from the exact expected
   argument sequences (unknown subcommand, missing/duplicate/unknown flags,
   wrong flag order, missing flag values, extra trailing args) must cause exit
   code 2 with no output.
   Flag order is strict and positional:

- verify-segment must be: verify-segment --blob <path> --proof <path> [--strict-chunk-padding]
  (no reordering or interleaving)
- batch-range-verify must be: batch-range-verify --input <path> [--strict-chunk-padding]

VALID CLI FORMS:

- verify-segment:
  python merkle_membership_tool.py verify-segment --blob BLOB --proof PROOF
  python merkle_membership_tool.py verify-segment --blob BLOB --proof PROOF --strict-chunk-padding

- batch-range-verify:
  python merkle_membership_tool.py batch-range-verify --input FILE
  python merkle_membership_tool.py batch-range-verify --input FILE --strict-chunk-padding

## PROOF JSON REQUIREMENTS

A proof file must contain a JSON object with required fields:
segment_start, segment_length, leaf_hashes, siblings, root,
chunk_count, tree_height, algorithm, version
And optional field:
comment

Structural rules:

- No extra keys beyond these (except optional comment).
- All integer fields must be >= 0.
- algorithm must equal "sha256".
- version must equal 1.
- leaf_hashes must be a list of lowercase 64-hex strings.
- siblings must be a list of objects with keys hash, side, height.
- Sibling heights must be strictly increasing and contiguous.
- root must be a lowercase 64-hex string.
- chunk_count must equal len(leaf_hashes).
- segment_length must equal chunk_count \* 1024.
- segment_start must be a multiple of 1024.

Tree height rules:

- If chunk_count == 0, tree_height must be 0 and siblings must be empty.
- If chunk_count >= 2 and chunk_count is NOT already an exact power of two,
  the declared subtree tree_height in the proof MUST equal log2(next_pow2(chunk_count))
  (e.g., 3 leaves → pad to 4 → tree_height == 2).

  Static proof check (STRUCTURE):

  For chunk_count >= 2 that are not powers of two, the relationship
  tree_height == log2(next_pow2(chunk_count)) is a STRUCTURAL property of the
  proof. You MUST enforce this during proof prevalidation (before reading the blob or
  computing any hashes).
  • If this static check fails in single-proof mode: exit 3 with no output.
  • In batch mode: classify the entry as STRUCTURE.

  For chunk_count values that ARE powers of two (e.g., 1, 2, 4, ...), an undersized
  tree_height must be caught by the extended positioning bounds (chunk_index_start/end
  < 2^tree_height) and classified as a positioning failure:
  • single-proof mode: exit 4 with NO OUTPUT
  • batch mode: classify as ROOT
  A too-large tree_height for power-of-two chunk_count is still caught later by the
  runtime Merkle-height consistency check.

  For chunk_count == 1, prevalidation only checks that tree_height is an integer ≥ 0;
  the exact value is not treated as structural and is checked later at runtime.

  - If a mismatch is ever observed at this stage, it indicates an internal
    consistency failure and MUST be treated as STRUCTURE:
    • single-proof mode: exit 3 with no output  
     • batch mode: classify the entry as STRUCTURE.
    Correct solutions should never hit this path in normal operation.

Empty segment rules:

- For segment_length == 0:
  chunk_count = 0
  leaf_hashes empty
  siblings empty
  tree_height = 0
  expected subtree root = SHA256 of empty bytes

Any structural violation causes exit 3.

## BLOB VALIDATION

Let blob_size = size of the blob in bytes.

1. Basic numeric constraints

   - segment_start, segment_length, and chunk_count MUST be ≥ 0.

2. Empty segment (chunk_count == 0)

   - segment_length MUST be 0.
   - segment_start MUST be ≤ blob_size.
   - Any violation is a STRUCTURE error -> exit 3.

3. Non-empty segment (chunk_count > 0)
   - segment_start MUST be ≤ blob_size.
     - segment_start > blob_size is a STRUCTURE error → exit 3.
     - segment_start == blob_size is allowed. If chunk_count == 1, the final
       chunk is physically empty (0 bytes) and is handled by the final-chunk
       rules below. If chunk_count > 1, chunk 0 is non-final and will be short,
       which is a STRUCTURE error by the non-final-chunk rule.
   - The proof’s segment_length field is **logical**: it MUST equal
     chunk_count \* 1024 and describes the Merkle segment length
     any implicit zero-padding in the final chunk.
   - To validate against the actual blob:
     - For each chunk index i from 0 to chunk_count-1:
       - Compute the offset = segment_start + i \* 1024.
       - Read up to 1024 bytes starting at offset.
       - If i < chunk_count - 1 (a NON-FINAL chunk):
         - You MUST obtain exactly 1024 bytes from the blob. If fewer bytes
           are available (offset ≥ blob_size or offset+1024 crosses EOF),
           this is a STRUCTURE error → exit 3.
       - If i == chunk_count - 1 (the FINAL chunk):
         - It is allowed for this chunk to be shorter than 1024 bytes:
           - With --strict-chunk-padding:
             any short final chunk (< 1024 bytes) MUST immediately fail as:
             LEAF_MISMATCH:<index> and exit with status code 4.
           - Without --strict-chunk-padding:
             deterministically pad missing bytes with zeros up to 1024 bytes
             before hashing.

## VERIFICATION PIPELINE

The verification pipeline MUST run strictly in the following order.
Each stage defines exactly which exit codes and outputs are allowed.

1.  Segment extraction from blob

    - Compute blob_size.
    - If chunk_count == 0:
      • segment_length must be 0.
      • segment_start must be ≤ blob_size.
      • siblings must be empty, and tree_height must be 0.
      Any violation → STRUCTURE error → exit 3 with no output.
    - If chunk_count > 0:
      • segment_start must be ≤ blob_size.
        (segment_start > blob_size is STRUCTURE → exit 3 with no output.)
      • For each chunk index i in [0, chunk_count-1]:
      offset = segment_start + i\*1024

    - If i < chunk_count-1 (NON-FINAL chunk):
      You MUST be able to read a full 1024 bytes from the blob.
      If fewer bytes are available → STRUCTURE error → exit 3.

    - If i == chunk_count-1 (FINAL chunk):
      The final chunk MAY be shorter than 1024 bytes:
      • With --strict-chunk-padding:
      any short final chunk (< 1024 bytes) MUST immediately fail as:
      LEAF_MISMATCH:<index> and exit with status code 4.
      • Without --strict-chunk-padding:
      Pad missing bytes deterministically with zeros to 1024 bytes.

      • This rule replaces any naive “segment_length > blob_size” check:
      ONLY non-final short chunks are structural errors.

2.  Split into exactly chunk_count logical chunks

    - NON-FINAL chunks MUST be exactly 1024 bytes.
    - FINAL chunk follows the short-chunk rules above.
    - Short final chunk ≠ structural error.  
      Short non-final chunk = structural error.

3.  Compute leaf hashes twice (redundant hashing)
    a. mm_hash_chunks (sequential slicing)
    b. mm_hash_indexed (indexed extraction)

    - If the two sequences differ → STRUCTURE error → exit 3 with no output.
    - Do NOT compare computed leaf hashes to proof["leaf_hashes"] yet.
      That comparison MUST occur only after all extended positioning rules
      have passed (so positioning failures cannot be misreported as
      LEAF_MISMATCH).

4.  Compute subtree Merkle root twice
    • Using mm_merkle_iter and mm_merkle_rec.

    - If roots or heights differ → STRUCTURE error → exit 3.
    - Odd-count duplication rule applies at every level.
    - Compare computed subtree_height to proof["tree_height"] for any
      chunk_count >= 2 (chunk_count == 1 is handled by the “Runtime tree-height
      consistency” rules below):

      For chunk_count values that are not powers of two, the static proof check
      (`tree_height == log2(next_pow2(chunk_count))`) MUST already have been enforced
      during prevalidation.

      For power-of-two chunk_count, an undersized tree_height should have already
      been rejected by the chunk_index_start/end positioning bound BEFORE you reach
      this runtime height comparison. If you do reach this point, the index bounds
      have passed and the runtime-computed subtree_height from mm_merkle_iter/mm_merkle_rec
      must equal proof["tree_height"].

      - If a mismatch is observed here, treat it as a STRUCTURE error
        (internal consistency failure):
        • single-proof mode: exit 3 with no output  
         • batch mode: classify the entry as STRUCTURE.
        Well-structured solutions should not hit this case.

5.  EXTENDED POSITIONING checks
    Apply all subtree alignment, height relations, and sibling-height ordering
    rules exactly as specified.
    Any violation MUST:
    • exit with status code 4
    • produce NO OUTPUT
    (Classified as ROOT in batch mode.)

6.  They MUST be checked before:
    - emitting any LEAF_MISMATCH output
    - sibling folding
    - final root comparison

    If any extended positioning rule fails:

    • the tool MUST immediately terminate
    • exit with status code 4
    • produce NO OUTPUT whatsoever (no INVALID, no VERIFIED)
    • must NOT continue to sibling folding or root comparison.

    In batch mode, extended-position violations are classified as ROOT errors.

7.  Runtime tree-height consistency (chunk_count == 1)

    After computing the subtree Merkle root and height (and only after extended
    positioning has passed):

    - If chunk_count == 1 and computed_height != proof["tree_height"]:
      This is a verification failure:
      • single-proof mode: print INVALID and exit 4
      • batch mode: classify the entry as ROOT
      This INVALID short-circuits the remainder of verification; do not emit
      LEAF_MISMATCH in this case.

8.  LEAF HASH MATCH (after positioning)

    This check is performed ONLY after all extended positioning rules have
    passed.

    - If computed leaf hashes differ from proof["leaf_hashes"]:
      Print exactly: LEAF_MISMATCH:<index>
      Exit 4.

## EXTENDED SUBTREE POSITIONING RULES

If chunk_count > 0:

- Compute effective_leaves = next power of two >= chunk_count.
- subtree_height = log2(effective_leaves).

- Define h_subtree_max = subtree_height. Because the siblings operate strictly
  above the segment subtree, every sibling’s height MUST satisfy:
  sibling.height >= h_subtree_max + 1.

  If any sibling has height <= h_subtree_max, this is an extended positioning
  violation and MUST:
  • in single-proof mode: immediately exit with status code 4 and no output
  • in batch mode: classify the entry as ROOT.

  This is the “h_subtree_max relation” referenced in the tests (e.g., for
  chunk_count = 2 → subtree_height = 1, a sibling at height = 1 violates this
  rule).

- For chunk_count >= 2, tree_height is determined solely by chunk_count as defined
  in the Tree height rules, and siblings operate “on top” of that subtree.
  For chunk_count == 1, tree_height is treated as part of the verification logic
  (see “Runtime tree-height consistency”).
- Compute chunk_index_start = segment_start // 1024
  chunk_index_end = chunk_index_start + chunk_count - 1
  Both must be < 2^tree_height and lie in a valid subtree alignment.
  This bound applies to both ends independently:
  • If chunk_index_start >= 2^tree_height → positioning failure (exit 4, no output).
  • If chunk_index_end >= 2^tree_height → positioning failure (exit 4, no output).
  Examples that MUST trigger this short-circuit:
    - tree_height = 0 → only index 0 is valid; segment_start = 1024 (index 1) fails.
    - chunk_count = 2 with tree_height = 0 → chunk_index_end = 1, bound = 1 → fail.
  In batch mode these classify as ROOT.
- Let left_siblings be count of siblings with side == "left".
  Global alignment rule:
  chunk_index_start must be divisible by 2^(subtree_height + left_siblings)

Any violation of extended positioning rules must exit with status code 4 with NO OUTPUT.
In batch mode such violations classify as ROOT.

IMPORTANT — PIPELINE SHORT-CIRCUIT RULE:

Extended-positioning violations MUST immediately terminate the verification
pipeline. After detecting such a violation:
• exit with status code 4
• produce NO OUTPUT whatsoever
• do NOT proceed to sibling folding or final root check.


## SIBLING FOLDING

- Siblings must be processed strictly in ascending height.
- At each step, sibling.height must equal current height.
- Combine hashes based on side (left/right).
- After all siblings, the final height must equal tree_height + len(siblings),
  otherwise exit 4.
- Proof JSON must be UTF-8 and parseable; malformed JSON or file read errors
  are structural errors and you must exit with status code 3.
- JSON parsing failures (e.g., json.load/json.loads throwing) must be caught
  as structural: single mode → exit 3 with no output; batch mode → print
  "BATCH STRUCTURE ERROR" and exit 3.

## FINAL ROOT CHECK

This stage is reached **ONLY if ALL previous checks have passed**, including:
• structural prevalidation  
• blob and chunk extraction  
• leaf hashing (both redundant methods)  
• leaf hash match vs proof["leaf_hashes"]  
• Merkle root & height consistency (iter and rec)  
• ALL extended subtree positioning rules  
• ALL sibling folding rules

If ANY earlier step failed (including extended-position violations), the tool
must NOT reach this stage.

Final Root Comparison:

- If computed_root != proof["root"]:
  print "INVALID"
  exit 4
- Otherwise:
  print "VERIFIED"
  exit 0

## Runtime tree-height consistency (after Merkle computation)

After computing the subtree Merkle root and height using both mm_merkle_iter and
mm_merkle_rec:

Redundant Merkle implementations must agree.

If the roots or heights returned by mm_merkle_iter and mm_merkle_rec differ,
this is an internal consistency failure and MUST be treated as STRUCTURE:
• single-proof mode: exit 3 with no output
• batch mode: classify the entry as STRUCTURE.

Let computed_height be the common height from the two implementations.

If chunk_count >= 2:

computed_height MUST equal log2(next_pow2(chunk_count)) (this should already
hold because of the static tree-height rule for non-power-of-two counts and the
positioning bounds for power-of-two counts).

If it ever fails, it is also a STRUCTURE error (internal bug):
• single-proof mode: exit 3 with no output
• batch mode: classify as STRUCTURE.
Undersized proof tree_height values for power-of-two chunk_count should have been
caught by the chunk_index_start/end positioning check and must not be
reclassified here.

If chunk_count == 1:

Compare computed_height with proof["tree_height"].

If they differ, this MUST be treated as a verification failure, not structural:
• single-proof mode: print INVALID and exit 4.
• batch mode: classify the entry as ROOT.
This INVALID short-circuits the remainder of verification; do not emit
LEAF_MISMATCH in this case.

## BATCH MODE RULES

The batch input JSON must be a list of objects:
{ "blob": "/app/abs/path", "proof": "/app/abs/path" }
All paths must be absolute under /app/.
Any structural issue → print "BATCH STRUCTURE ERROR" and exit 3.
Malformed JSON in the batch file is structural and must emit exactly that
message with exit code 3.

For each entry:

- Execute the verify-segment pipeline internally.
- Do not exit early; classify the first detected error:
  STRUCTURE, IO, LEAF, or ROOT
  using priority: STRUCTURE < IO < LEAF < ROOT
- On failure, print:
  FAILED <blob_path> <reason>
- On success, print nothing.

After all entries:

- If none failed:
  print "ALL VERIFIED"
  exit 0
- If failures exist:
  sort FAILED lines lexicographically by blob_path
  print them
  exit 4
- Batch verification must honor --strict-chunk-padding for every entry.
- Structural problems outrank IO problems when both are possible.

## EXIT CODES

Only these codes may be emitted:
0 : success
2 : CLI usage error (must produce no output)
3 : structural or IO error (malformed/invalid JSON, missing/extra fields,
type/range violations, blob/proof read failures, segment bound failures)
4 : verification failure (leaf mismatch, Merkle errors, strict-padding violations,
positioning rule failures, root mismatch)
