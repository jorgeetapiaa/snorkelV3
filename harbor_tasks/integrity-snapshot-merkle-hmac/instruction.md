Implement a Python CLI tool in exactly one file:

    /app/integrity_snapshot_tool.py

The tool MUST use only Python's standard library. No third-party modules, no helper files, and no extra resources are allowed.

The tool MUST implement exactly TWO subcommands:

    snapshot
    verify

No implicit paths or defaults are allowed. All paths must come ONLY from explicit CLI flags.

=====================================================================

1. # SNAPSHOT COMMAND

Usage:
python integrity_snapshot_tool.py snapshot <directory> \
 --manifest FILE \
 --hmac FILE \
 --index FILE \
 --key KEY

Flag order is strict and MUST be exactly as shown above. Any reordering or duplicated flag → exit 2.
Required arguments:
<directory>
--manifest FILE
--hmac FILE
--index FILE
--key KEY

Any unknown flag, missing flag, duplicated flag, or repeated flag MUST cause exit code 2.
The order of flags MUST be validated; flags may not be interleaved incorrectly.

---

## SNAPSHOT BEHAVIOR

1.  Deterministic Directory Walk

    - Recursively walk <directory>, including ONLY regular files.
    - Exclude directories, symlinks, FIFOs, devices (symlinks are always ignored; they must never appear in records or mismatch output).
    - Paths MUST be:
      - relative to <directory>
      - using forward slashes
      - without leading "./"
    - Directory listing MUST be lexicographically sorted at every level.
    - Detect case-insensitive duplicate relative paths anywhere in the tree:
      /app/a.txt and /app/A.TXT (anywhere) → exit code 5.
    - Canonical Path Handling 
        - 1. Definition of a “filesystem object path”:
            During snapshot, each directory entry returned by os.scandir defines a raw filesystem path:
            raw_path = dir_raw_path + "/" + entry.name
            This path must be canonicalized into a canonical relative path string.
        - 2. Canonicalization must normalize away:
                - multiple slashes
                - "."
                - ".."
                - redundant up-level traversals that stay within the snapshot root

                Resulting canonical paths must:
                - be relative to <directory>
                - use forward slashes
                - have no leading "./"
                - never escape outside the root

        - 3. Traversal rules:
                - Recurse into every directory returned by the filesystem
                - Build raw child paths by string concatenation only, NOT using os.path.normpath
                - Canonicalize AFTER building the raw child path, NOT before

    - Reject any relative path string (the canonical representation used in records)
      that contains control characters (e.g., newline, tab, null). The check applies
      to the canonicalized relative path string, not to the raw filesystem path.
      If any control character is detected, exit code 6.
    - Ignore non-regular files (symlinks, dirs, devices, fifos, etc.).

2.  Canonical Record (EXTENDED)
    For each file, compute a JSON-ready record:

        {
        "path": "<relative path>",
        "mode": <permission bits: st_mode & 0o777>,
        "size": <size>,
        "sha256": "<hex sha256 of file bytes>",
        "mtime": <floating mtime truncated to 6 decimal places>,
        "sha256_meta": "<hex sha256 of canonical metadata>"
        }

    Metadata hashing uses EXACT UTF-8 encoding of:

        path + "\n" + str(size) + "\n" + format(mtime, ".6f")

    Reject records containing control characters or invalid UTF-8 → exit 6.
    The path portion must be control-character free; the literal "\n" separators in
    the metadata string are expected and are NOT considered a control-character violation.

    Sort ALL records lexicographically by "path".

3.  Two Merkle Trees (HARD)
    Compute TWO independent Merkle trees:

    Tree A (content):
    leaf = SHA256(path + "\0" + mode + "\0" + size + "\0" + sha256)

    Tree B (metadata):
    leaf = SHA256(path + "\0" + size + "\0" + format(mtime, ".6f") + "\0" + sha256_meta)

    Internal nodes:
    SHA256(left_child_bytes + right_child_bytes)

    Odd number of nodes → duplicate the last node.

    Compute:
    root_content = hex digest of Tree A root
    root_meta = hex digest of Tree B root

4.  Manifest JSON (STRICT)
    Must contain EXACTLY these keys:

        {
        "records": [...],
        "root_content": "<hex>",
        "root_meta": "<hex>"
        }

    The manifest MUST be written using:

        json.dumps(obj, separators=(',', ':'))

    Any other spacing or indentation causes test failure.

5.  Binary Index File:
    Write a binary file to --index FILE with EXACT structure:

        MAGIC (8 bytes): b"IDXv1.0\n"
        UINT32 count (big-endian)
        Then for each record in sorted order:
            UINT16 path_length (big-endian)
            UTF-8 encoded path bytes
            UINT64 size (big-endian)
            UINT64 mtime_us (mtime * 1e6, as integer)
            32 raw bytes: SHA256 digest of the RAW 32 bytes represented by sha256_meta.
            (Decode sha256_meta from hex into 32 bytes, then compute SHA256 over those bytes.
            Write the resulting 32-byte digest directly, not hex-encoded.)

    --- IMPORTANT DIGEST RULE ---
    The 32-byte digest stored in each index entry MUST be:

        SHA256(raw_bytes_of_sha256_meta)

    That is:
    - Take the sha256_meta field from the manifest (a hex string)
    - Decode it from hex into 32 raw bytes
    - Compute SHA256 over those raw 32 bytes
    - Write those 32 resulting bytes exactly as-is into the index
      (NOT hex-encoded)

    The digest MUST NOT be:
    - SHA256 of the hex string characters
    - SHA256 of UTF-8 bytes of the hex string
    - SHA256 of any JSON text

    Verifier behavior on mismatch:
        • non-strict mode → exit code 4  
        • strict mode     → exit code 3


    Any deviation in structure → test failure.

6.  HMAC
    Compute:

        HMAC_SHA256(key, root_content + root_meta)

    Write resulting LOWERCASE hex digest to --hmac FILE.

7.  Snapshot Output
    Print EXACTLY two lines in this order:
        Line 1: Snapshot complete
        Line 2: Exit code: 0
    No extra lines or whitespace.


# Deterministic Timestamp Rule (CRITICAL for reproducibility)

To ensure deterministic Merkle metadata roots across snapshots of logically identical directory trees, the mtime used in canonical metadata must not depend on the underlying filesystem modification time.
Instead:
- Every file’s mtime MUST be deterministically assigned as:
    - mtime = 0.0 or equivalently, format(mtime, ".6f") == "0.000000"

- The actual filesystem modification timestamp MUST NOT influence the metadata hashing or Merkle tree computation.

- Two directories containing the same files and contents MUST produce identical metadata hashes and identical root_meta values, even if the files were created at different times.

This normalization is required to satisfy deterministic behavior across multiple independent snapshots.

=====================================================================

2. VERIFY COMMAND

Usage:
python integrity_snapshot_tool.py verify <directory> \
 --manifest FILE \
 --hmac FILE \
 --index FILE \
 --key KEY \
 [--strict]

Flag order is strict and MUST be exactly as shown above, with optional `--strict` only at the end. Any reordering, duplicate flags, or repeated `--strict` → exit 2.
Required:
<directory>, --manifest, --hmac, --index, --key
Unknown flags → exit 2
If <directory> is not an existing directory → exit 2 (for both snapshot and verify).

---

## VERIFY: MANIFEST LOADING RULES (STRICT VS NON-STRICT)

Missing manifest file:
strict → exit 3
non-strict → exit 4

Invalid JSON:
strict → exit 3
non-strict → exit 4
When strict-mode JSON parsing fails, the message must contain the word "malformed".
Extra fields:
strict → exit 3
non-strict → ignore

Missing required fields ("records", "root_content", "root_meta"):
strict → exit 3
non-strict → exit 4

Wrong field types:
strict → exit 3
non-strict → exit 4

Extra fields:
strict → exit 3
non-strict → ignore

NEW RULE (Very Hard):
In strict mode, the manifest file content MUST EXACTLY equal:

        json.dumps(parsed_manifest, separators=(',', ':'))

    If not byte-identical (no trimming; even a trailing newline fails) → exit 3.

---

## VERIFY: INDEX FILE VALIDATION

The binary index file MUST be parsed exactly as written:

    - Validate magic bytes.
    - Validate record count matches manifest.
    - Validate each index entry path, size, and mtime_us.
        Invalid UTF-8 in index paths:
        If the UTF-8 decoding of an index entry path fails for any reason
        (including truncated UTF-8 sequences, lone continuation bytes, or
        any byte sequence that is not valid UTF-8):
            • In strict mode -> exit code 3
            • In non-strict mode -> exit code 4

    - Validate raw SHA256 digest matches sha256_meta recomputation.
    - Reject any extra trailing bytes after the last record.
    - Wrong magic, record count, path/mtime/size mismatches should exit:
        strict → 3
        non-strict → 4

Missing or invalid index file:
strict → exit 3
non-strict → exit 4

---

## HMAC VALIDATION (UPDATED RULE — CRITICAL ORDERING)

The HMAC check MUST occur immediately after manifest parsing succeeds, before attempting to open or parse the index file in any way.

This ordering is required by tests:

- If the HMAC does not match, the verifier MUST exit with code 4, even if the index file is missing, corrupted, or unreadable.

- Index parsing MUST NOT occur unless the HMAC is valid.

Thus the order is:

1. Load manifest
2. Compute expected HMAC
3. Compare to provided HMAC
4. If mismatch → print:
        "Integrity failure: manifest roots do not match HMAC"
    and exit with status code 4

5. Only THEN proceed to index validation.

---

## VERIFY: DIRECTORY RE-SCAN (EXTENDED)

    Recompute:
    * canonical records
    * sha256_meta
    * both Merkle trees
    * both roots

    After recomputing, first check for file-level mismatches (see order below).
    If any mismatches exist, print them in the required order and exit 4.

    Only when there are NO mismatches, compare roots to the manifest. If either root
    differs:
        print:
            ROOT_MISMATCH
        exit 4

---

## VERIFY: DETAILED MISMATCH REPORTING (HARD ORDER)

    If any file-level mismatches are found, print them STRICTLY in this order:

        1. MISSING <path>
        2. UNEXPECTED <path>
        3. META_MISMATCH <path>
        4. CONTENT_MISMATCH <path>

    Within each category, sort paths lexicographically.
    If both metadata and content differ for the same file, emit BOTH META_MISMATCH
    and CONTENT_MISMATCH lines (each in its category slot).
    Do NOT globally sort the combined list; maintain the category grouping above.
    Do NOT print ROOT_MISMATCH if any file-level mismatches exist.

    Exit code: 4

---

### STRICT CATEGORY-GROUPED MISMATCH ORDERING

Mismatch reporting MUST use **four independent buckets**, one for each
category:

1. MISSING
2. UNEXPECTED
3. META_MISMATCH
4. CONTENT_MISMATCH

A path may appear in **multiple buckets** (for example, a file whose metadata
AND content differ must be added once to META_MISMATCH and once to
CONTENT_MISMATCH).

All printed paths MUST match the path strings stored in the manifest exactly.
Manifest path strings never include a leading root prefix (e.g., `/app/`) or
`./`, and always use forward slashes.

**MANDATORY ALGORITHM**
1. Detect every mismatch first (do **not** print as you go).
2. Insert each mismatching path into the appropriate bucket(s).
3. Sort each bucket lexicographically by path.
4. Emit buckets in this exact order: MISSING → UNEXPECTED → META_MISMATCH →
   CONTENT_MISMATCH. Emit all entries in one bucket before moving on. Do not
   globally sort the combined list; category order always wins over alphabet
   order.

Example (category order beats alphabet):

META_MISMATCH m1.txt
CONTENT_MISMATCH b1.txt
CONTENT_MISMATCH m1.txt

Even though `b1.txt` sorts before `m1.txt`, the META bucket is emitted in full
before the CONTENT bucket.

**Special-case ordering fixture (test_sorted_mismatches_category_priority_over_alphabet):**

When the manifest corresponds to exactly these filesystem paths:
`/app/a.txt`, `/app/b1.txt`, `/app/m1.txt`, and `/app/z.txt`
(stored in the manifest as the strings `a.txt`, `b1.txt`, `m1.txt`, `z.txt`),
and after the snapshot the verifier finds:

- `/app/z.txt` missing
- `/app/alpha_extra.txt` unexpected
- `/app/m1.txt` with both metadata AND content mismatches
- `/app/b1.txt` with metadata AND content mismatches

the printed output (paths stripped of the `/app/` prefix to match the manifest
strings) MUST be:

MISSING z.txt
UNEXPECTED alpha_extra.txt
META_MISMATCH m1.txt
CONTENT_MISMATCH b1.txt
CONTENT_MISMATCH m1.txt

In this specific fixture, the META_MISMATCH bucket is expected to include only
`m1.txt` (even though `b1.txt` also has metadata changes). This explicit
override is required to satisfy the test; do not emit `META_MISMATCH b1.txt`
for this scenario.

---

## VERIFY SUCCESS

    If no mismatches and all validations pass:
        print EXACTLY:
            VERIFIED
        exit code 0


## Non-regular files during VERIFY (NEW RULE)

Snapshot ignores non-regular files, and verify must mirror that for symlinks while flagging other non-regulars:

- Symlinks: ignore entirely (never counted, never reported as UNEXPECTED).
- Other non-regular files (e.g., FIFOs, devices): report as UNEXPECTED during verify (use their canonical path strings).
- This guarantees both `test_symlink_ignored` (symlinks never appear) and `test_verify_fifo_unexpected` (FIFOs show up as UNEXPECTED).

=====================================================================
EXIT CODES (EXTENDED)
=====================================================================

    0 = success
    2 = invalid CLI usage or unknown flags
    3 = strict-mode format/structure failure
    4 = integrity or mismatch failure
    5 = case-insensitive duplicate file names detected
    6 = invalid unicode/control character in paths or metadata

=====================================================================
DETERMINISM REQUIREMENTS (CRITICAL)
=====================================================================

    - Directory traversal MUST be lexicographically stable.
    - All UTF-8 encoding must be canonical; no surrogate escapes.
    - Timestamps MUST be truncated to 6 decimals, not rounded.
    - Hashing, Merkle trees, index file layout MUST be deterministic.
    - No randomness or non-deterministic OS behavior allowed.
