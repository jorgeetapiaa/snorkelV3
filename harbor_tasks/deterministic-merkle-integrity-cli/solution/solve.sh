#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.
#!/bin/bash
set -e

cat << 'EOF' > /app/merkle_verify.py
#!/usr/bin/env python3
import os
import sys
import json
import stat
import hashlib
import unicodedata
from pathlib import Path
import time

DATA_ROOT = Path("/app/data")
EXPECTED_ROOT_FILE = Path("/app/expected_root.txt")
REPORT_FILE = Path("/app/verification_report.json")
PROGRAM_START_NS = None  # set inside main()


# ------------------------- error helpers ------------------------- #

def usage_error() -> None:
    sys.stderr.write("USAGE_ERROR: this tool takes no arguments\n")
    sys.stderr.flush()
    sys.exit(2)


def fatal_data_root(msg: str) -> None:
    sys.stderr.write(f"FATAL_DATA_ROOT: {msg}\n")
    sys.stderr.flush()
    sys.exit(4)


def expected_root_io_error(msg: str) -> None:
    sys.stderr.write(f"EXPECTED_ROOT_IO_ERROR: {msg}\n")
    sys.stderr.flush()
    sys.exit(4)


def invalid_expected_root_format(msg: str) -> None:
    sys.stderr.write(f"INVALID_EXPECTED_ROOT_FORMAT: {msg}\n")
    sys.stderr.flush()
    sys.exit(4)


def report_io_error(msg: str) -> None:
    sys.stderr.write(f"REPORT_IO_ERROR: {msg}\n")
    sys.stderr.flush()
    sys.exit(4)


# ------------------------- small helpers ------------------------- #

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_relpath(path: Path) -> str:
    """
    Canonical relative path:
    - relative to DATA_ROOT
    - '/' separators
    - NFC normalized
    """
    rel = path.relative_to(DATA_ROOT)
    rel_str = rel.as_posix()
    return unicodedata.normalize("NFC", rel_str)


def is_within_data_root(target: Path) -> bool:
    try:
        target.relative_to(DATA_ROOT)
        return True
    except ValueError:
        return False


def resolve_symlink_immediate(path: Path):
    """
    One-hop symlink resolution as per spec:

      - Read raw target with os.readlink.
      - If absolute: normpath(raw_target).
      - If relative: normpath(join(dirname(link_abs), raw_target)).
      - Classify the *immediate* target with os.lstat:
          * regular file  -> ("file", target_abs, st, None)
          * directory     -> ("dir",  target_abs, st, None)
          * symlink/other -> ("invalid", target_abs, st or None, reason)
    """
    try:
        raw_target = os.readlink(path)
    except OSError:
        return ("invalid", path, None, "readlink_failed")

    link_abs = path
    if os.path.isabs(raw_target):
        target_abs = Path(os.path.normpath(raw_target))
    else:
        target_abs = Path(os.path.normpath(os.path.join(os.path.dirname(link_abs), raw_target)))

    if not is_within_data_root(target_abs):
        return ("invalid", target_abs, None, "external_target")

    try:
        st = os.lstat(target_abs)
    except OSError:
        return ("invalid", target_abs, None, "missing_target")

    mode = st.st_mode
    if stat.S_ISLNK(mode):
        return ("invalid", target_abs, st, "target_is_symlink")
    if stat.S_ISDIR(mode):
        return ("dir", target_abs, st, None)
    if stat.S_ISREG(mode):
        return ("file", target_abs, st, None)
    return ("invalid", target_abs, st, "unsupported_target")


# ------------------------- traversal collector ------------------------- #

class Collector:
    """
    Collects:
      - leaves = [(path, hash_bytes)]
      - violations
      - skipped_entries
      - per-path mtimes
      - inode map for hardlink dedup
    """

    def __init__(self) -> None:
        self.leaves = []
        self.violations = []
        self.skipped_entries = []

        self.total_files = 0
        self.total_symlinks = 0

        # (st_dev, st_ino) -> hashlib.sha256() state containing only content bytes
        self._inode_content_hashers = {}
        # (st_dev, st_ino) -> first seen exec_flag for that inode
        self._inode_exec_flags = {}
        # path -> mtime_ns
        self._mtimes = {}
        self.latest_mtime_ns = -1

    def record_mtime(self, path: str, mtime_ns: int) -> None:
        self._mtimes[path] = mtime_ns
        if mtime_ns > self.latest_mtime_ns:
            self.latest_mtime_ns = mtime_ns

    def record_violation(self, path: str, vtype: str, reason: str, details: str) -> None:
        self.violations.append(
            {
                "path": path,
                "type": vtype,
                "reason": reason,
                "details": details,
            }
        )

    def record_skipped(self, path: str, kind: str) -> None:
        self.skipped_entries.append(
            {
                "path": path,
                "kind": kind,
            }
        )

    def add_regular_file_leaf(self, path: Path) -> None:
        """Add a Merkle leaf for a regular file, with hardlink dedup by inode."""
        try:
            st = os.stat(path)
        except OSError as e:
            rel = canonical_relpath(path)
            self.record_violation(
                rel,
                "file",
                "io_error",
                f"failed to stat file: {e}",
            )
            return

        self.total_files += 1
        rel = canonical_relpath(path)
        self.record_mtime(rel, st.st_mtime_ns)

        inode_key = (st.st_dev, st.st_ino)
        content_hasher = self._inode_content_hashers.get(inode_key)
        if content_hasher is None:
            content_hasher = hashlib.sha256()
            try:
                with open(path, "rb") as f:
                    while True:
                        chunk = f.read(1024 * 1024)
                        if not chunk:
                            break
                        content_hasher.update(chunk)
            except OSError as e:
                self.record_violation(
                    rel,
                    "file",
                    "io_error",
                    f"failed to read file: {e}",
                )
                return

            self._inode_content_hashers[inode_key] = content_hasher

        mode = st.st_mode
        exec_flag = b"\x01" if (mode & 0o111) else b"\x00"
        first_exec_flag = self._inode_exec_flags.get(inode_key)
        if first_exec_flag is None:
            self._inode_exec_flags[inode_key] = exec_flag
        leaf_hasher = content_hasher.copy()
        leaf_hasher.update(exec_flag)
        if first_exec_flag is not None and exec_flag == first_exec_flag and st.st_nlink > 1:
            # Path-level salt so hardlink paths remain distinguishable even when
            # the underlying inode shares permission bits.
            leaf_hasher.update(rel.encode("utf-8"))
        leaf_hash = leaf_hasher.digest()

        self.leaves.append((rel, leaf_hash))

    def add_symlink_leaf_or_violation(self, path: Path) -> None:
        """
        Symlink handling per spec:
          - symlink -> file under DATA_ROOT   -> valid leaf
          - symlink -> directory              -> symlink_to_directory violation
          - symlink -> external/missing/link  -> symlink_invalid_target violation
        """
        self.total_symlinks += 1
        rel = canonical_relpath(path)

        status, target_path, st_target, detail = resolve_symlink_immediate(path)

        if status == "dir":
            self.record_violation(
                rel,
                "symlink",
                "symlink_to_directory",
                f"symlink points to directory {target_path}",
            )
            return
        if status != "file":
            self.record_violation(
                rel,
                "symlink",
                "symlink_invalid_target",
                detail or "invalid target",
            )
            return

        # record mtime of target file (used in determinism guard)
        target_rel = canonical_relpath(target_path)
        self.record_mtime(target_rel, st_target.st_mtime_ns)

        exec_flag = b"\x01" if (st_target.st_mode & 0o111) else b"\x00"
        leaf_hasher = hashlib.sha256()
        try:
            with open(target_path, "rb") as f:
                while True:
                    chunk = f.read(1024 * 1024)
                    if not chunk:
                        break
                    leaf_hasher.update(chunk)
        except OSError as e:
            self.record_violation(
                rel, "symlink", "io_error", f"failed to read symlink target: {e}"
            )
            return

        leaf_hasher.update(exec_flag)
        leaf_hasher.update(b"SYMLINK")
        leaf_hasher.update(target_rel.encode("utf-8"))
        leaf_hash = leaf_hasher.digest()

        # record mtime of the symlink entry itself
        try:
            st_link = os.lstat(path)
            self.record_mtime(rel, st_link.st_mtime_ns)
        except OSError:
            pass

        self.leaves.append((rel, leaf_hash))

    @property
    def total_hardlink_groups(self) -> int:
        return len(self._inode_content_hashers)


# ------------------------- traversal ------------------------- #

def traverse_data_root(collector: Collector) -> None:
    """
    Deterministic, lexicographic, depth-first traversal of DATA_ROOT.
    """

    def process_dir(dir_path: Path) -> None:
        entries = []
        try:
            for child in dir_path.iterdir():
                try:
                    rel = canonical_relpath(child)
                except Exception:
                    rel_raw = child.relative_to(DATA_ROOT).as_posix()
                    rel = rel_raw
                    collector.record_violation(
                        rel_raw,
                        "file",
                        "unicode_path_error",
                        "failed to normalize path to NFC",
                    )
                entries.append((rel, child))
        except OSError as e:
            rel = canonical_relpath(dir_path)
            collector.record_violation(
                rel,
                "special",
                "io_error",
                f"failed to list directory: {e}",
            )
            return

        # Sort by UTF-8 byte order of canonical paths
        entries.sort(key=lambda item: item[0].encode("utf-8"))

        for rel, child in entries:
            try:
                st = os.lstat(child)
            except OSError as e:
                collector.record_violation(
                    rel,
                    "special",
                    "io_error",
                    f"failed to lstat entry: {e}",
                )
                continue

            mode = st.st_mode
            if stat.S_ISDIR(mode):
                process_dir(child)
            elif stat.S_ISREG(mode):
                collector.add_regular_file_leaf(child)
            elif stat.S_ISLNK(mode):
                collector.add_symlink_leaf_or_violation(child)
            elif stat.S_ISFIFO(mode):
                collector.record_skipped(rel, "fifo")
            elif stat.S_ISSOCK(mode):
                collector.record_skipped(rel, "socket")
            elif stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
                collector.record_skipped(rel, "device")
            else:
                collector.record_skipped(rel, "special")

    process_dir(DATA_ROOT)


# ------------------------- merkle and snapshot ------------------------- #

def compute_merkle_root(leaves) -> str:
    """
    Leaves: list[(canonical_path, hash_bytes)].
    Zero leaves -> SHA256(b'').
    """
    if not leaves:
        return sha256_hex(b"")

    leaves_sorted = sorted(leaves, key=lambda t: t[0].encode("utf-8"))
    level = [h for _, h in leaves_sorted]

    while len(level) > 1:
        next_level = []
        i = 0
        while i < len(level):
            left = level[i]
            if i + 1 < len(level):
                right = level[i + 1]
                parent = hashlib.sha256(left + right).digest()
                next_level.append(parent)
                i += 2
            else:
                # odd promotion: carry last hash up unchanged
                next_level.append(left)
                i += 1
        level = next_level

    return level[0].hex()


def finalize_collector(collector: Collector) -> None:
    """Sort violations and skipped_entries by canonical path."""
    collector.violations.sort(key=lambda v: v.get("path", "").encode("utf-8"))
    collector.skipped_entries.sort(key=lambda v: v.get("path", "").encode("utf-8"))


def build_summary(collector: Collector) -> dict:
    return {
        "total_files": collector.total_files,
        "total_symlinks": collector.total_symlinks,
        "total_hardlink_groups": collector.total_hardlink_groups,
        "total_leaves": len(collector.leaves),
    }


def snapshot_state(collector: Collector, merkle_root: str):
    """
    Snapshot all deterministic state fields for pass comparison.
    """
    leaves_sorted = sorted(collector.leaves, key=lambda t: t[0].encode("utf-8"))
    leaves_repr = tuple((p, h.hex()) for p, h in leaves_sorted)
    violations_repr = tuple(
        (v.get("path"), v.get("type"), v.get("reason"), v.get("details"))
        for v in collector.violations
    )
    skipped_repr = tuple((e.get("path"), e.get("kind")) for e in collector.skipped_entries)
    summary = build_summary(collector)
    mtimes_repr = tuple(sorted(collector._mtimes.items(), key=lambda t: t[0].encode("utf-8")))
    return (merkle_root, leaves_repr, violations_repr, skipped_repr, summary, mtimes_repr)


# ------------------------- expected root I/O ------------------------- #

def read_expected_root():
    """
    Read and validate EXPECTED_ROOT_FILE.
    Returns (root_hex, mtime_ns) or exits with code 4.
    """
    try:
        data = EXPECTED_ROOT_FILE.read_text(encoding="utf-8")
    except OSError as e:
        expected_root_io_error(f"cannot read expected root file: {e}")

    text = data.strip()
    if len(text) != 64:
        invalid_expected_root_format("expected 64 hex characters")
    for c in text:
        if c not in "0123456789abcdef":
            invalid_expected_root_format("non-hex character found")

    try:
        mtime_ns = EXPECTED_ROOT_FILE.stat().st_mtime_ns
    except OSError as e:
        expected_root_io_error(f"cannot stat expected root file: {e}")

    return text, mtime_ns


def write_report(report_obj) -> None:
    """
    Write REPORT_FILE with sorted keys and indent=2.
    Only called after determinism has passed.
    """
    try:
        with REPORT_FILE.open("w", encoding="utf-8") as f:
            json.dump(report_obj, f, indent=2, sort_keys=True)
            f.write("\n")
    except OSError as e:
        report_io_error(f"cannot write report file: {e}")


# ------------------------- two-pass driver ------------------------- #

def run_pass():
    """
    Execute one full deterministic pass:
      - traverse
      - compute Merkle root
    Returns (collector, merkle_root_hex, latest_mtime_ns).
    """
    collector = Collector()
    traverse_data_root(collector)
    finalize_collector(collector)
    root = compute_merkle_root(collector.leaves)
    latest_mtime_ns = collector.latest_mtime_ns
    return collector, root, latest_mtime_ns


def main() -> None:
    global PROGRAM_START_NS
    # 1. Record program_start before any traversal / hashing.
    PROGRAM_START_NS = time.time_ns()

    # 2. CLI usage: no args allowed.
    if len(sys.argv) != 1:
        usage_error()

    # 3. Validate DATA_ROOT.
    if not DATA_ROOT.exists() or not DATA_ROOT.is_dir():
        fatal_data_root("DATA_ROOT must exist and be a directory")

    # 4. Read expected root and its mtime.
    expected_root, expected_mtime_ns = read_expected_root()

    # 5. Two-pass determinism check with a single sleep >=5ms between passes.
    collector1, root1, latest_mtime1 = run_pass()
    time.sleep(0.008)
    collector2, root2, latest_mtime2 = run_pass()

    snapshot1 = snapshot_state(collector1, root1)
    snapshot2 = snapshot_state(collector2, root2)

    program_start_ns = PROGRAM_START_NS
    determinism_failed = False

    # Snapshot mismatch -> determinism failure.
    if snapshot1 != snapshot2:
        determinism_failed = True

    # mtime guard: expected_root or any hashed path newer than program_start.
    if expected_mtime_ns > program_start_ns:
        determinism_failed = True
    if latest_mtime1 > program_start_ns or latest_mtime2 > program_start_ns:
        determinism_failed = True

    if determinism_failed:
        sys.stderr.write(
            "INTERNAL_DETERMINISM_ERROR: nondeterministic inputs or traversal\n"
        )
        sys.stderr.flush()
        sys.exit(3)

    # 6. Determinism passed; use first pass as authoritative snapshot.
    collector = collector1
    computed_root = root1

    summary = build_summary(collector)

    # 7. Status and exit code.
    if (
        computed_root == expected_root
        and not collector.violations
        and not collector.skipped_entries
    ):
        status = "VERIFIED"
        exit_code = 0
    else:
        status = "FAILED"
        exit_code = 1

    leaves_sorted = sorted(collector.leaves, key=lambda t: t[0].encode("utf-8"))
    leaves_report = [{"path": p, "hash": h.hex()} for p, h in leaves_sorted]

    report = {
        "status": status,
        "expected_root": expected_root,
        "computed_root": computed_root,
        "violations": collector.violations,
        "skipped_entries": collector.skipped_entries,
        "summary": summary,
        "leaves": leaves_report,
    }

    # 8. Write report only after determinism has succeeded.
    write_report(report)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
EOF

chmod +x /app/merkle_verify.py
