This task is to build a fully deterministic Merkle verification CLI that walks
`/app/data`, hashes files/symlinks per the rules below, compares the Merkle root
to `/app/expected_root.txt`, and writes a structured report. All logic must live
in a single Python file using only the standard library.

You must implement a Python-only CLI tool in exactly one file:

      /app/merkle_verify.py

All logic MUST live inside this file. No external libraries beyond the Python standard library are allowed.
The working directory during evaluation will always be:

      /app

=====================================================================

# 1. CLI REQUIREMENTS

=====================================================================

The tool MUST support EXACTLY ONE valid invocation:

      python merkle_verify.py

- No flags, no positional arguments, no environment variables.
- If ANY argument or flag is supplied (including -h, --help), the tool MUST:
  • Write one line to stderr starting with "USAGE_ERROR"
  • Exit with code 2
  • MUST NOT write /app/verification_report.json

Valid exit codes:
0 — Verification succeeded, no violations
1 — Verification failed (root mismatch or integrity violations)
2 — CLI usage error
3 — Internal determinism failure
4 — Input/output or format error (fatal)

=====================================================================

# 2. FIXED PATHS

=====================================================================

The program MUST always operate on these fixed locations:

      DATA_ROOT = /app/data
      EXPECTED_ROOT_FILE = /app/expected_root.txt
      REPORT_FILE = /app/verification_report.json

DATA_ROOT MUST exist and be a directory.
If not:
• Print "FATAL_DATA_ROOT ..." to stderr
• Exit code 4 (without writing report)

=====================================================================

# 3. MERKLE TREE DEFINITIONS (DETERMINISTIC)

=====================================================================

All operations must be deterministic across runs, independent of:
• OS directory entry order
• Creation order
• Thread scheduling (if concurrency is used)

All path strings MUST be: 
- Relative to DATA_ROOT 
- Normalized to Unicode NFC 
- Using "/" separators 
- Included in lexicographic order by UTF-8 byte encoding

File system traversal (canonical and repeatable):
• Start at DATA_ROOT ("." as the canonical relative path).
• Use a stack/queue of directories; process in lexicographic order by canonical
relative path (NFC, UTF-8 byte order).
• For each directory, list entries (via os.scandir or equivalent), build each
child canonical relative path, and sort those paths before processing.
• Recurse depth-first in that sorted order; do not rely on filesystem order.
• Do NOT follow directory symlinks; they become violations (see section 6).
• Skip sockets/FIFOs/devices but still record them (see section 4).
• Directories themselves are never leaves and are not hashed.

# Normalization error handling:
• If a filesystem entry name cannot be converted to NFC without raising a
  UnicodeDecodeError or UnicodeError, the tool MUST NOT treat this as a fatal
  input/format error.
• Instead, the tool must decode the raw filename bytes using the filesystem
  encoding with surrogateescape, apply NFC normalization where possible, and
  continue processing deterministically.
• Such paths MUST still be included in traversal, hashing, and summary counts.
• These situations MUST NOT trigger exit code 4 (fatal error).
• Only I/O failures involving unreadable directories/files cause exit code 4;
  normalization issues alone do not.

=====================================================================

# 4. WHAT TO INCLUDE / SKIP

=====================================================================

INCLUDE:
• Regular files (leaves)
• Symlinks (special rules, see section 5)

SKIP (but record in report):
• Sockets
• FIFOs
• Block/char devices
• Any unsupported types
If any skipped entries are encountered, verification MUST still write the report
but the overall result is FAILED (exit code 1). Skipped entries are never
treated as success.

Directories NOT hashed as leaves.

=====================================================================

# 5. LEAF HASHING

=====================================================================

For regular files:

      leaf_input = file_bytes || mode_flag
      leaf_hash  = SHA256(leaf_input)

where:
mode_flag = b'\x01' if executable bit set (any of 0o111)
b'\x00' otherwise

The executable flag is **path-specific**: compute it with os.lstat for each
filesystem path. Hardlinks to the same inode may have different permission bits;
when their mode_flag differs, their leaf hashes must differ even though the
underlying content bytes are identical.

Because some filesystems report identical st_mode for every hardlink, you must
still keep leaf hashes path-specific when st_nlink > 1. A safe approach is to
append a deterministic path salt (e.g., the canonical relative path UTF-8
bytes) when you detect multiple hardlinks and the per-path mode_flag matches
the first seen for that inode. This preserves per-path identity and prevents
hardlink leaves from collapsing into a single hash.

File bytes MUST be hashed in streaming chunks (cannot assume file fits in memory).

=====================================================================

# 6. SYMLINK HANDLING

=====================================================================

For a symlink L:

1. Let link_abs be the absolute path to L under DATA_ROOT.
   (For example: link_abs = os.path.join(DATA_ROOT, canonical_relpath_of_L).)

2. Call raw_target = os.readlink(L) to obtain the literal target path from the filesystem (this may be relative or absolute).

3. Resolve a one-step absolute candidate target path target_abs without following any further symlinks:

   - If raw_target is an absolute path (starts with /):
     - target_abs = os.path.normpath(raw_target)
   - If raw_target is a relative path:
     - target_abs = os.path.normpath(os.path.join(os.path.dirname(link_abs), raw_target))
   - You MUST NOT use os.path.realpath or any API that resolves symlink chains; only normalize the path text with normpath.

4. A symlink target is considered “under DATA_ROOT” only if, after this normalization,
   os.path.commonpath([DATA_ROOT, target_abs]) == DATA_ROOT.
   Otherwise it is an external path and must be treated as invalid.

5. After computing target_abs, use os.lstat(target_abs) (not stat) to classify the immediate target:
   - If it is a regular file and target_abs is under DATA_ROOT → valid symlink case.
   - If it is a directory under DATA_ROOT → symlink_to_directory violation.
   - If it is a symlink, or lstat fails, or it lies outside DATA_ROOT → symlink_invalid_target violation.
   - You MUST NOT follow any further symlink hops; symlink→symlink (or cycles) are treated as invalid at this step.

Cases:

      • Symlink → Regular file under DATA_ROOT:
            leaf_input (exact order, no separators):
                target_file_bytes
                || mode_flag_of_target (b'\x01' if target is executable, else b'\x00')
                || b"SYMLINK"
                || canonical_target_relpath_utf8 (UTF-8 bytes of the target path,
                   relative to DATA_ROOT, NFC-normalized, "/" separators)
            leaf_hash = SHA256(leaf_input)
            Include as a leaf
            The leaf is keyed by the symlink path; the canonical target path is
            only used inside the hash payload above.

            Path usage for symlink leaves:
                  - The leaf key (the string used for sorting leaves and for "path" fields in the report) is always the symlink’s own canonical relative path.
                  - Inside the symlink’s leaf_input, the target path is embedded as:
                        - canonical_target_relpath_utf8 = normalize_to_nfc(os.path.relpath(target_abs, DATA_ROOT))
                           then encoded to UTF-8 bytes.
                  - This canonical_target_relpath_utf8 is never used for leaf ordering or as the "path" in the report. It only affects the hash payload.

      • Symlink → Directory:
            Record violation {reason: "symlink_to_directory"}
            Do NOT include in Merkle tree

      • Symlink → external path, nonexistent path, another symlink (even if that symlink would ultimately resolve under DATA_ROOT), or any cycle:
            - Record a violation for the symlink’s own path with reason: "symlink_invalid_target".
            - Do NOT hash any bytes for this symlink and do NOT add a leaf entry for it.
            - Still increment summary.total_symlinks by 1.
            - This symlink never contributes to summary.total_leaves.

         In combination with the report rules (section 11), any such violation will force:
            - "status": "FAILED" and
            - exit code 1
            once determinism has passed, even if the computed Merkle root matches the expected root.

      Additional rules:
      • Only the immediate target is inspected; if it is a symlink, treat as invalid
      without further resolution.
      • The canonical path used in leaf_input for valid symlinks is the resolved
      target's canonical relative path (not the link's path).
      • The symlink's own path is the one reported in violations/summary counts.

Example: symlink to file vs. symlink to symlink

      - Consider the following under /app/data:
            - file.txt — regular file with content "hello".
            - first — symlink with target file.txt (relative).
            - second — symlink with target "first".

      - Behavior:
            - first:
                  - raw_target = file.txt, resolved as target_abs = /app/data/file.txt.
                  - target_abs is under DATA_ROOT and is a regular file → valid symlink leaf.

            - second:
                  - raw_target = "first", resolved as target_abs = /app/data/first.
                  - target_abs points to a symlink (immediate target is a symlink) → invalid.
                  - Record a violation { "path": "second", "type": "symlink", "reason": "symlink_invalid_target", ... }.
                  - Do not add a leaf for second.

      - Summary for this scenario:
            - total_files = 1 (for file.txt),
            - total_symlinks = 2 (for first and second),
            - total_leaves = 2 (one file leaf + one symlink leaf for first),
            - violations include "path": "second", "reason": "symlink_invalid_target".

=====================================================================

# 7. HARDLINK HANDLING

Hardlinks must deduplicate *only the underlying file content*, identified by `(st_dev, st_ino)`.

Rules:

- **Content hashing is per inode**  
  For each unique `(st_dev, st_ino)` encountered among regular files, the program
  MUST read the file’s bytes exactly once (streaming, not all-at-once) to obtain:

        content_bytes = the exact raw byte stream of that file
        content_hash  = SHA256(content_bytes)

  The content_hash represents the file content **only** and does not include the mode flag.

- **Leaf hashing is per path (not per inode)**  
      Each hardlink path must still produce its own **leaf_hash**, computed as:
            leaf_input = content_bytes || mode_flag_for_this_path
            leaf_hash = SHA256(leaf_input)

      where:
      - `mode_flag_for_this_path` = `b'\x01'` if *this path* has any executable bit set, else `b'\x00'`
      - You MUST compute `mode_flag_for_this_path` using `os.lstat(path)` for each hardlink path.
        Do not reuse the mode bits from the first path you saw.
      - The mode/executable flag **must be evaluated separately for every hardlink path**, even though content is shared.
      - If two hardlink paths have different permission bits, their leaf hashes **must differ**; do not reuse any inode-level leaf hash or inode-level executable flag.
      - The `leaf_input` must concatenate the actual file bytes (`content_bytes`) with the per-path flag. Do NOT substitute `content_hash` in place of `content_bytes` when building `leaf_input`.
      - Do NOT deduplicate leaves across hardlinks: even when two hardlink paths point
        to the same inode, each path must produce its own leaf entry keyed by that
        path. If the mode flags differ, the leaf hashes must differ; if the mode
        flags match, you may keep the same hash or (recommended) append a deterministic
        per-path salt (such as the canonical relative path bytes) when `st_nlink > 1`
        so that hardlink leaves never collapse due to inode-level metadata reuse.

      Common pitfall (do NOT do this):
      - Memoizing a single leaf hash per inode or reusing the first path's mode bits
        will fail. Example: `/app/data/a` (mode 0o644) and `/app/data/b` (mode 0o755)
        share an inode. You must emit two leaves keyed by "a" and "b" with different
        hashes because the per-path mode_flag differs.

- **One leaf per hardlink path**  
      Every hardlink path corresponds to a separate Merkle leaf, but all reuse the same inode-level `content_bytes`.

- **Summary counts:**  
      - `total_hardlink_groups` = number of unique `(st_dev, st_ino)` in regular files  
      - `total_files` counts all file paths, including hardlinks  
      - `total_leaves` counts one leaf per file path 

Concrete hardlink example:

- Two paths `/app/data/a` and `/app/data/b` are hardlinks to the same inode.
- Bytes are read once for that inode (`content_bytes = b"x"` in the test).
- Permissions:
      - `a` is `0o644` → `mode_flag_for_this_path = b"\x00"`
      - `b` is `0o755` → `mode_flag_for_this_path = b"\x01"`
- Leaf hashes:
      - `leaf_a = SHA256(content_bytes || b"\x00")`
      - `leaf_b = SHA256(content_bytes || b"\x01")`
- The report MUST contain both leaves with different hashes, even though they share the same inode and content.

=====================================================================

# 8. MERKLE TREE CONSTRUCTION

=====================================================================

Leaves ordered by canonical relative path (UTF-8 byte order).
For symlink leaves, the ordering key is the symlink’s canonical relative path (the same path that appears in "path" fields), not the target’s canonical path.

If zero leaves:
root = SHA256(b"")

Otherwise:
• Build an ordered list of (canonical_path, leaf_hash_bytes) sorted by
canonical_path (UTF-8 byte order). Use raw digest bytes for hashing; use hex
strings only for report output.
• On each tree level: pairwise left||right → SHA256(left||right) for parents.
An odd leftover element is promoted unchanged (no duplication).
• With exactly one leaf, the Merkle root is that leaf hash (no extra hashing).
• Final remaining hash bytes → Merkle root hex (lowercase).

Determinism is mandatory. If your own consistency checks fail:
• Print "INTERNAL_DETERMINISM_ERROR ..." to stderr
• Exit code 3

=====================================================================

# 9. EXPECTED ROOT FILE FORMAT

=====================================================================

EXPECTED_ROOT_FILE must:
• exist
• be readable
• contain exactly one lowercase hex SHA256 (64 chars) after stripping whitespace

If unreadable:
• Print "EXPECTED_ROOT_IO_ERROR ..." to stderr
• Exit code 4 (do NOT write the report)

If format invalid:
• Print "INVALID_EXPECTED_ROOT_FORMAT ..." to stderr
• Exit code 4 (do NOT write the report)

=====================================================================

# 10. VERIFICATION LOGIC

=====================================================================

      The following order is mandatory:
      1. Record program_start = current time BEFORE any traversal or hashing.
      2. Reject any CLI args (section 1).
      3. Validate DATA_ROOT exists and is a directory (section 2).
      4. Validate EXPECTED_ROOT_FILE exists, is readable, and is a lowercase
         64-char hex digest; capture its mtime.
      5. Run the deterministic two-pass check EXACTLY as below. The report must
         only be written if this check passes.

      Two-pass determinism algorithm (do not deviate):
      • Define run_pass() that performs a full traversal using the rules in
        sections 3–7 and returns a snapshot:
            - leaves: list[(canonical_path, leaf_hash_hex)] sorted by path
            - violations: sorted list as it would appear in the report
            - skipped_entries: sorted list as it would appear in the report
            - summary totals (files, symlinks, hardlink groups, leaves)
            - merkle_root_hex computed from the ordered leaves
            - latest_mtime seen across every path touched for hashing
              (file bytes, hardlink siblings, symlink targets) and across the
              symlink entries themselves
      • Execute pass1 = run_pass()
      • Sleep once for at least 5ms (e.g., time.sleep(0.008)).
      • Execute pass2 = run_pass()
      • Determinism check:
            - If ANY field of pass1 differs from pass2 (paths, hashes,
              violations, skipped lists, summary totals, or roots), determinism
              failed.
            - Independently, if expected_root.txt mtime > program_start OR
              either pass reports a latest_mtime > program_start, treat it as a
              determinism failure even if snapshots match.
      • On determinism failure:
            - Print "INTERNAL_DETERMINISM_ERROR ..." to stderr
            - Exit with code 3
            - MUST NOT create, open, truncate, or write /app/verification_report.json.
              The determinism failure path (exit 3) MUST leave REPORT_FILE absent.
            - Do NOT continue to mismatch/root comparison.
            - Do NOT create, truncate, or partially write REPORT_FILE at any
              point before this check completes. The report is only written
              after determinism is confirmed.
            - Determinism is checked BEFORE any root comparison. If pass1 != pass2,
              you immediately exit 3 and leave no report behind (not even an
              empty/truncated file).

      If determinism passes:
      • Use pass1 snapshot as the authoritative data (roots, leaves, counts).
      • Compare computed_root (pass1.merkle_root_hex) to expected_root.

If computed_root == expected_root AND no violations:
• status = "VERIFIED"
• exit code 0

Else:
• status = "FAILED"
• exit code 1
All successful runs that reach this phase (even failures) must be fully
deterministic across repeated executions with identical inputs (byte-for-byte
identical verification_report.json when rerun).

=====================================================================

# 11. REPORT FORMAT

=====================================================================

Write JSON to:

      /app/verification_report.json

Required structure:

      {
        "status": "VERIFIED" | "FAILED",
        "expected_root": "<hex>" | null,
        "computed_root": "<hex>" | null,
        "violations": [
            {
              "path": "relative/path",
              "type": "file" | "symlink" | "special",
              "reason": "<code>",
              "details": "<string>"
            }
        ],
        "skipped_entries": [
            { "path": "relative/path", "kind": "socket|fifo|device" }
        ],
        "leaves": [
            { "path": "relative/path", "hash": "<leaf_hash_hex>" }
        ],
        "summary": {
          "total_files": <int>,
          "total_symlinks": <int>,
          "total_hardlink_groups": <int>,
          "total_leaves": <int>
        }
      }

JSON MUST:
• Use UTF-8
• Use sorted keys
• Pretty print (indent=2)
• Sort violations & skipped_entries by canonical path
• Sort leaves by canonical path; each leaf hash is a lowercase hex digest of the per-path leaf_input
• If violations exist OR skipped_entries is non-empty, status must be "FAILED"
and exit code must be 1 even when computed_root == expected_root.
• Summary counting rules:

- total_files: counts every regular file path encountered (hardlinks count once per path)
- total_symlinks: counts every symlink encountered, even if it becomes a violation
- total_hardlink_groups: counts unique (st_dev, st_ino) pairs for regular files
- total_leaves: counts only hashed leaves (regular files + valid symlink leaves; invalid symlinks do not add leaves)

If report cannot be written:
• This case ONLY applies after determinism has passed and you have decided
to produce a report for exit code 0 or 1.
• Print "REPORT_IO_ERROR ..." to stderr
• Exit code 4
• In this case you MAY have created a partial or empty REPORT_FILE, but
you MUST NOT attempt to write any report at all for exit codes 2 or 3.

=====================================================================

# 12. ERROR PRECEDENCE RULES

=====================================================================

      1. CLI usage error → exit 2, NO report.
      2. Missing/invalid data root or expected_root → exit 4, NO report.
      3. Internal determinism failure → exit 3, NO report.
         In all of (1)–(3), /app/verification_report.json MUST NOT exist after
         the program exits.
      4. Normal computation (only if determinism passes):
            - violations OR skipped_entries → write report + exit 1
            - mismatch between expected_root and computed_root → write report + exit 1
            - verified (no violations, roots match) → write report + exit 0

Determinism failure always takes precedence over mismatches or violations: if
pass1 != pass2 or any mtime rule is tripped, you must exit 3 and leave
REPORT_FILE absent, even if roots would otherwise mismatch.

=====================================================================

# 13. CONSTRAINTS & NOTES

=====================================================================

      • Only Python standard library allowed.
      • Single file: /app/merkle_verify.py
      • No network, no multiprocessing that breaks determinism.
      • Must run deterministically across all environments.
