import os
import stat
import hashlib
from pathlib import Path


SRC_ROOT = Path("/opt/labyrinth/source")
DST_ROOT = Path("/app/labyrinth")


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _collect_tree(root: Path) -> dict[str, dict]:
    """
    Collects a description of the filesystem graph without following symlinks.
    Keyed by relative POSIX path.
    """
    out: dict[str, dict] = {}

    # Include root itself
    st = os.lstat(root)
    out["."] = {
        "type": "dir",
        "mode": stat.S_IMODE(st.st_mode),
    }

    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dp = Path(dirpath)

        # os.walk won't follow symlink dirs when followlinks=False, but it may still list them
        # as "files" (not dirnames). We handle everything via lstat below.

        entries = list(dirnames) + list(filenames)
        for name in entries:
            p = dp / name
            rel = p.relative_to(root).as_posix()
            st = os.lstat(p)

            if stat.S_ISLNK(st.st_mode):
                out[rel] = {
                    "type": "symlink",
                    "target": os.readlink(p),
                }
            elif stat.S_ISDIR(st.st_mode):
                out[rel] = {
                    "type": "dir",
                    "mode": stat.S_IMODE(st.st_mode),
                }
            elif stat.S_ISREG(st.st_mode):
                out[rel] = {
                    "type": "file",
                    "mode": stat.S_IMODE(st.st_mode),
                    "size": st.st_size,
                    "sha256": _sha256_file(p),
                    "ino": st.st_ino,   # only meaningful within a single tree
                    "dev": st.st_dev,
                }
            else:
                out[rel] = {
                    "type": "other",
                    "mode": stat.S_IMODE(st.st_mode),
                }

    return out


def _hardlink_groups(tree: dict[str, dict]) -> set[tuple[str, ...]]:
    """
    Returns the set of hardlink equivalence classes as tuples of paths.
    Only includes groups of size >= 2. Uses (dev, ino) within that tree.
    """
    groups: dict[tuple[int, int], list[str]] = {}
    for rel, meta in tree.items():
        if meta.get("type") != "file":
            continue
        key = (meta["dev"], meta["ino"])
        groups.setdefault(key, []).append(rel)

    result: set[tuple[str, ...]] = set()
    for paths in groups.values():
        if len(paths) >= 2:
            result.add(tuple(sorted(paths)))
    return result


def test_destination_exists() -> None:
    assert SRC_ROOT.exists(), "Source tree missing (bad image build?)"
    assert DST_ROOT.exists(), "/app/labyrinth missing"
    # Destination root must be a real directory, not a symlink to the source tree.
    st = os.lstat(DST_ROOT)
    assert stat.S_ISDIR(st.st_mode), "/app/labyrinth is not a directory"
    assert not stat.S_ISLNK(st.st_mode), "/app/labyrinth must not be a symlink"


def test_structure_types_and_metadata_match() -> None:
    src = _collect_tree(SRC_ROOT)
    dst = _collect_tree(DST_ROOT)

    assert set(dst.keys()) == set(src.keys()), "Destination tree paths differ from source"

    for rel, sm in src.items():
        dm = dst[rel]
        assert dm["type"] == sm["type"], f"type mismatch at {rel}: {dm['type']} != {sm['type']}"

        if sm["type"] == "dir":
            assert dm["mode"] == sm["mode"], f"dir mode mismatch at {rel}"
        elif sm["type"] == "file":
            assert dm["mode"] == sm["mode"], f"file mode mismatch at {rel}"
            assert dm["size"] == sm["size"], f"file size mismatch at {rel}"
            assert dm["sha256"] == sm["sha256"], f"file content mismatch at {rel}"
        elif sm["type"] == "symlink":
            assert dm["target"] == sm["target"], f"symlink target mismatch at {rel}"
        else:
            # If you introduce FIFOs/devices later, you can harden this.
            assert dm.get("mode") == sm.get("mode"), f"mode mismatch at {rel}"


def test_hardlinks_preserved() -> None:
    src = _collect_tree(SRC_ROOT)
    dst = _collect_tree(DST_ROOT)

    src_groups = _hardlink_groups(src)
    dst_groups = _hardlink_groups(dst)

    assert src_groups == dst_groups, (
        "Hardlink relationships not preserved.\n"
        f"source groups={sorted(src_groups)}\n"
        f"dest groups={sorted(dst_groups)}"
    )


def test_symlink_cycles_not_followed_but_preserved() -> None:
    # Ensure the known cyclic symlinks exist with exact targets.
    expected = {
        "dir2/self": ".",
        "cycle/a": "../cycle/b",
        "cycle/b": "../cycle/a",
        "dir1/to_dir2": "../dir2",
        "dir2/back_to_dir1": "../dir1",
    }

    dst = _collect_tree(DST_ROOT)
    for rel, target in expected.items():
        assert rel in dst, f"missing expected symlink {rel}"
        assert dst[rel]["type"] == "symlink", f"{rel} is not a symlink in destination"
        assert dst[rel]["target"] == target, f"{rel} target mismatch in destination"


def test_dangling_symlink_preserved() -> None:
    dst = _collect_tree(DST_ROOT)
    assert "dangling" in dst, "dangling symlink missing in destination"
    assert dst["dangling"]["type"] == "symlink", "dangling is not a symlink in destination"
    assert dst["dangling"]["target"] == "nowhere", "dangling target mismatch"


def test_source_tree_not_agent_writable() -> None:
    """
    The source labyrinth under /opt/labyrinth/source must remain immutable to the agent:
    no directories or files should be group/world-writable.
    This guards the 'Do not modify source' constraint via filesystem permissions.
    """
    assert SRC_ROOT.exists(), "Source tree missing (bad image build?)"

    for dirpath, dirnames, filenames in os.walk(SRC_ROOT, topdown=True, followlinks=False):
        dp = Path(dirpath)
        st_dir = os.lstat(dp)
        mode_dir = stat.S_IMODE(st_dir.st_mode)
        assert not (
            mode_dir & 0o022
        ), f"Source directory {dp} is group/world-writable (mode {oct(mode_dir)})"

        for name in filenames:
            p = dp / name
            st_file = os.lstat(p)
            # Symlink permission bits are not relevant for agent mutability here.
            if stat.S_ISLNK(st_file.st_mode):
                continue
            mode_file = stat.S_IMODE(st_file.st_mode)
            assert not (
                mode_file & 0o022
            ), f"Source file {p} is group/world-writable (mode {oct(mode_file)})"
