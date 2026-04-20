import hashlib
import json
import os
import struct
import subprocess
import zlib

import pytest

BIN = "/app/bin/btinspect"
TORRENT = "/app/data/sample.torrent"
FILES_DIR = "/app/data/files"
OUT = "/app/output"


class OD:
    """Ordered bencode dict preserving key order and byte ranges for each value."""

    def __init__(self):
        self.items = []

    def get(self, k):
        for kk, v, _, _ in self.items:
            if kk == k:
                return v
        return None

    def range(self, k):
        for kk, _, vs, ve in self.items:
            if kk == k:
                return (vs, ve)
        return None

    def keys(self):
        return [kk for kk, _, _, _ in self.items]


def bdecode(data, i=0):
    """Parse bencode without assuming sorted keys. Returns (value, new_index)."""
    c = data[i:i + 1]
    if c == b"i":
        j = data.index(b"e", i)
        return int(data[i + 1:j]), j + 1
    if c.isdigit():
        j = data.index(b":", i)
        length = int(data[i:j])
        start = j + 1
        end = start + length
        return data[start:end], end
    if c == b"l":
        i += 1
        out = []
        while data[i:i + 1] != b"e":
            v, i = bdecode(data, i)
            out.append(v)
        return out, i + 1
    if c == b"d":
        i += 1
        od = OD()
        while data[i:i + 1] != b"e":
            k, i = bdecode(data, i)
            vs = i
            v, i = bdecode(data, i)
            od.items.append((k, v, vs, i))
        return od, i + 1
    raise ValueError(f"bad char at {i}")


def bencode_canonical(v):
    """Re-encode bencode with sorted dict keys (for canonical comparison)."""
    if isinstance(v, int):
        return b"i" + str(v).encode() + b"e"
    if isinstance(v, bytes):
        return str(len(v)).encode() + b":" + v
    if isinstance(v, list):
        out = b"l"
        for x in v:
            out += bencode_canonical(x)
        return out + b"e"
    if isinstance(v, OD):
        items = sorted(v.items, key=lambda x: x[0])
        out = b"d"
        for k, val, _, _ in items:
            out += bencode_canonical(k) + bencode_canonical(val)
        return out + b"e"
    raise TypeError(f"bad type {type(v)}")


def run(*args, check=True):
    """Invoke the btinspect binary with the given arguments."""
    r = subprocess.run([BIN, *args], capture_output=True, text=True, timeout=120)
    if check:
        assert r.returncode == 0, f"btinspect {args} failed: {r.stderr}"
    return r


def load_torrent():
    """Read and parse the torrent file; return (raw, root_od, info_od, info_raw_bytes)."""
    with open(TORRENT, "rb") as f:
        raw = f.read()
    root, _ = bdecode(raw)
    info = root.get(b"info")
    vs, ve = root.range(b"info")
    return raw, root, info, raw[vs:ve]


def file_records():
    """Return list of (path_components_str, length, is_padding) from the info dict."""
    _, _, info, _ = load_torrent()
    recs = []
    for fe in info.get(b"files"):
        length = fe.get(b"length")
        path = [p.decode() for p in fe.get(b"path")]
        is_pad = len(path) > 0 and path[0] == ".pad"
        recs.append((path, length, is_pad))
    return recs


def read_disk_file(path_components):
    """Read a file from /app/data/files given its path component list."""
    with open(os.path.join(FILES_DIR, *path_components), "rb") as f:
        return f.read()


def concatenated_stream_with_padding():
    """Concatenate every file in torrent order, padding files included."""
    buf = b""
    for path, _length, _pad in file_records():
        buf += read_disk_file(path)
    return buf


def logical_payload():
    """Concatenate only non-padding files in torrent order."""
    buf = b""
    for path, _length, pad in file_records():
        if pad:
            continue
        buf += read_disk_file(path)
    return buf


def expected_info_hash():
    """Lowercase hex SHA1 of the raw info dict bytes as they appear in the torrent."""
    _, _, _, info_raw = load_torrent()
    return hashlib.sha1(info_raw).hexdigest()


def expected_trackers():
    """Derive trackers from announce-list (or announce) with duplicates removed, preserving order."""
    _, root, _, _ = load_torrent()
    al = root.get(b"announce-list")
    seen = set()
    out = []
    if al is not None:
        for tier in al:
            for url in tier:
                s = url.decode()
                if s not in seen:
                    seen.add(s)
                    out.append(s)
    else:
        a = root.get(b"announce")
        if a is not None:
            out.append(a.decode())
    return out


def expected_merkle():
    """Compute reference merkle root over piece hashes with power-of-two duplication padding."""
    _, _, info, _ = load_torrent()
    pieces = info.get(b"pieces")
    leaves = [pieces[i:i + 20] for i in range(0, len(pieces), 20)]
    n_orig = len(leaves)
    pow2 = 1
    while pow2 < n_orig:
        pow2 <<= 1
    while len(leaves) < pow2:
        leaves.append(leaves[-1])
    levels = 1
    while len(leaves) > 1:
        leaves = [hashlib.sha1(leaves[i] + leaves[i + 1]).digest() for i in range(0, len(leaves), 2)]
        levels += 1
    return leaves[0].hex(), n_orig, levels


def read_binary(path):
    """Read raw bytes from a file."""
    with open(path, "rb") as f:
        return f.read()


def read_text(path):
    """Read the raw text of a file."""
    with open(path) as f:
        return f.read()


def read_json(path):
    """Parse a JSON file."""
    return json.loads(read_text(path))


def pct_encode(s):
    """Reference percent encoding leaving the RFC 3986 unreserved set untouched."""
    unreserved = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~")
    out = []
    for ch in s.encode():
        if chr(ch) in unreserved:
            out.append(chr(ch))
        else:
            out.append(f"%{ch:02X}")
    return "".join(out)


@pytest.fixture(scope="module", autouse=True)
def fresh_run():
    """Clear outputs and invoke each subcommand once so the module tests run against a known state."""
    if os.path.isdir(OUT):
        for n in os.listdir(OUT):
            p = os.path.join(OUT, n)
            if os.path.isfile(p):
                os.remove(p)
    run("info")
    run("pieces")
    run("magnet")
    run("tree")
    run("filemap")
    run("compact")
    run("summary")
    run("extract", "80", "45")


def test_binary_is_executable():
    """The built btinspect binary must exist at /app/bin/btinspect and be executable."""
    assert os.path.isfile(BIN)
    assert os.access(BIN, os.X_OK)


def test_info_fields_and_values():
    """info.json must carry expected values derived from sample.torrent."""
    data = read_json(f"{OUT}/info.json")
    _, _, info, _ = load_torrent()
    assert data["name"] == info.get(b"name").decode()
    assert data["piece_length"] == info.get(b"piece length")
    assert data["num_pieces"] == len(info.get(b"pieces")) // 20
    visible = [r for r in file_records() if not r[2]]
    assert data["num_files"] == len(visible)
    assert data["total_length"] == sum(r[1] for r in visible)
    assert data["info_hash"] == expected_info_hash()


def test_info_field_order():
    """info.json must serialize name, piece_length, total_length, num_pieces, num_files, info_hash, trackers, files in that order."""
    raw = read_text(f"{OUT}/info.json")
    order = [
        '"name"',
        '"piece_length"',
        '"total_length"',
        '"num_pieces"',
        '"num_files"',
        '"info_hash"',
        '"trackers"',
        '"files"',
    ]
    indices = [raw.index(k) for k in order]
    assert indices == sorted(indices), f"bad field order: {list(zip(order, indices))}"


def test_info_hash_differs_from_canonical_reencode():
    """The info dict in sample.torrent is non canonical; SHA1 of a canonical re-encode must NOT equal the emitted info_hash, proving the agent sliced raw bytes instead of re-encoding."""
    _, _, info_od, info_raw = load_torrent()
    raw_hash = hashlib.sha1(info_raw).hexdigest()
    canonical_hash = hashlib.sha1(bencode_canonical(info_od)).hexdigest()
    assert raw_hash != canonical_hash, "precondition: generator must emit non canonical info dict"
    data = read_json(f"{OUT}/info.json")
    assert data["info_hash"] == raw_hash
    assert data["info_hash"] != canonical_hash


def test_info_hash_is_lowercase_hex_sha1():
    """info_hash must be a 40 char lowercase hex string."""
    data = read_json(f"{OUT}/info.json")
    h = data["info_hash"]
    assert len(h) == 40
    assert h == h.lower()
    int(h, 16)


def test_padding_files_excluded_from_files_output():
    """The files array in info.json must contain only non padding files in torrent order."""
    data = read_json(f"{OUT}/info.json")
    visible = [r for r in file_records() if not r[2]]
    assert len(data["files"]) == len(visible)
    for got, (path, length, _pad) in zip(data["files"], visible):
        assert got["path"] == "/".join(path)
        assert got["length"] == length
    all_paths = [e["path"] for e in data["files"]]
    assert not any(p.startswith(".pad/") for p in all_paths), "padding files leaked into files output"


def test_trackers_from_announce_list():
    """trackers must come from announce-list tiers in order with duplicates removed."""
    data = read_json(f"{OUT}/info.json")
    assert data["trackers"] == expected_trackers()
    assert "http://primary.example.com/announce" in data["trackers"]
    assert "udp://backup.example:6969" in data["trackers"]
    assert "http://backup2.example/ann" in data["trackers"]


def test_pieces_all_ok_on_pristine_data():
    """Every piece must verify against the info dict when data files are untouched."""
    data = read_json(f"{OUT}/pieces.json")
    _, _, info, _ = load_torrent()
    pieces = info.get(b"pieces")
    plen = info.get(b"piece length")
    stream = concatenated_stream_with_padding()
    assert len(data) == len(pieces) // 20
    for i, p in enumerate(data):
        assert p["index"] == i
        assert p["ok"] is True
        assert p["expected"] == p["actual"]
        assert p["expected"] == pieces[i * 20:(i + 1) * 20].hex()
        expected_len = min(plen, len(stream) - i * plen)
        assert p["length"] == expected_len


def test_pieces_are_sha1_of_padded_stream():
    """Each piece's digest must equal SHA1 of the corresponding chunk of the file-plus-padding stream."""
    stream = concatenated_stream_with_padding()
    _, _, info, _ = load_torrent()
    plen = info.get(b"piece length")
    data = read_json(f"{OUT}/pieces.json")
    for i, p in enumerate(data):
        chunk = stream[i * plen:(i + 1) * plen]
        assert p["actual"] == hashlib.sha1(chunk).hexdigest()


def test_magnet_format_with_trackers():
    """magnet.txt must be one line with xt, dn, xl then a tr param for each tracker in order."""
    raw = read_text(f"{OUT}/magnet.txt")
    assert "\n" not in raw
    data = read_json(f"{OUT}/info.json")
    prefix = f"magnet:?xt=urn:btih:{data['info_hash']}&dn={pct_encode(data['name'])}&xl={data['total_length']}"
    assert raw.startswith(prefix)
    tail = raw[len(prefix):]
    expected_tail = "".join(f"&tr={pct_encode(t)}" for t in data["trackers"])
    assert tail == expected_tail


def test_magnet_percent_encoding_of_unicode_name():
    """The name includes a non ASCII character and must be percent encoded byte by byte."""
    data = read_json(f"{OUT}/info.json")
    encoded = pct_encode(data["name"])
    assert "%E2%84%A2" in encoded, "expected UTF-8 bytes of U+2122 to be percent encoded"
    raw = read_text(f"{OUT}/magnet.txt")
    assert f"dn={encoded}" in raw


def test_magnet_tracker_percent_encoding():
    """Tracker URLs must be percent encoded (colon and slashes replaced)."""
    raw = read_text(f"{OUT}/magnet.txt")
    assert "tr=http%3A%2F%2Fprimary.example.com%2Fannounce" in raw
    assert "tr=udp%3A%2F%2Fbackup.example%3A6969" in raw


def test_tree_root_and_shape():
    """tree.json must contain root, leaves, levels in order matching the reference merkle computation."""
    root, leaves, levels = expected_merkle()
    raw = read_text(f"{OUT}/tree.json")
    assert raw.index('"root"') < raw.index('"leaves"') < raw.index('"levels"')
    data = json.loads(raw)
    assert data["root"] == root
    assert data["leaves"] == leaves
    assert data["levels"] == levels


def test_tree_levels_formula():
    """For the pristine corpus of six pieces, the tree must have four levels (leaves padded to eight)."""
    data = read_json(f"{OUT}/tree.json")
    assert data["leaves"] == 6
    assert data["levels"] == 4


def test_pieces_partial_last_chunk():
    """The final piece must report the actual remaining bytes, not the full piece length."""
    data = read_json(f"{OUT}/pieces.json")
    _, _, info, _ = load_torrent()
    plen = info.get(b"piece length")
    stream = concatenated_stream_with_padding()
    last = data[-1]
    expected_last_len = len(stream) - (len(data) - 1) * plen
    assert expected_last_len < plen, "precondition: last piece must be partial"
    assert last["length"] == expected_last_len
    assert last["ok"] is True


def test_extract_b_txt_slice():
    """Extracting the logical payload range for b.txt must match the actual file on disk."""
    recs = [r for r in file_records() if not r[2]]
    off = sum(r[1] for r in recs[:1])
    blen = recs[1][1]
    run("extract", str(off), str(blen))
    with open(f"{OUT}/slice_{off}_{blen}.bin", "rb") as f:
        data = f.read()
    expected = read_disk_file(recs[1][0])
    assert data == expected
    assert data == logical_payload()[off:off + blen]


def test_extract_crosses_file_boundary():
    """A slice that straddles two non-padding files must come from the logical payload, proving padding is skipped."""
    recs = [r for r in file_records() if not r[2]]
    boundary = recs[0][1]
    start = boundary - 10
    length = 20
    run("extract", str(start), str(length))
    with open(f"{OUT}/slice_{start}_{length}.bin", "rb") as f:
        data = f.read()
    assert data == logical_payload()[start:start + length]
    assert data[:10] == read_disk_file(recs[0][0])[-10:]
    assert data[10:] == read_disk_file(recs[1][0])[:10]


def test_extract_exact_end():
    """Extracting the final byte of the logical payload must succeed."""
    total = sum(r[1] for r in file_records() if not r[2])
    run("extract", str(total - 1), "1")
    with open(f"{OUT}/slice_{total - 1}_1.bin", "rb") as f:
        data = f.read()
    assert data == logical_payload()[-1:]


def test_extract_out_of_bounds_fails_without_writing():
    """An extract request beyond the logical payload must exit non zero and must not create the slice file."""
    total = sum(r[1] for r in file_records() if not r[2])
    target = f"{OUT}/slice_0_{total + 1}.bin"
    if os.path.exists(target):
        os.remove(target)
    r = subprocess.run([BIN, "extract", "0", str(total + 1)], capture_output=True, text=True, timeout=30)
    assert r.returncode != 0
    assert not os.path.exists(target)


def test_extract_rejects_bad_arguments():
    """extract must reject missing, malformed, and negative arguments."""
    for args in (["extract"], ["extract", "10"], ["extract", "abc", "5"], ["extract", "-1", "5"], ["extract", "0", "-1"], ["extract", "0", "5", "extra"]):
        r = subprocess.run([BIN] + args, capture_output=True, text=True, timeout=30)
        assert r.returncode != 0, f"expected failure for {args}"


def test_pretty_printed_outputs_with_trailing_newline():
    """Every JSON output must be pretty printed with two space indentation and end with a newline."""
    for name in ("info.json", "pieces.json", "tree.json", "filemap.json"):
        raw = read_text(os.path.join(OUT, name))
        assert raw.endswith("\n"), f"{name} missing trailing newline"
        indented = [ln for ln in raw.split("\n") if ln.startswith(" ")]
        assert indented, f"{name} is not pretty printed"
        for ln in indented:
            stripped = ln.lstrip(" ")
            lead = len(ln) - len(stripped)
            assert lead % 2 == 0, f"{name} non two-space indentation: {ln!r}"


def test_error_exit_on_invalid_invocation():
    """Invoking btinspect with no arguments, an unknown subcommand, or extra arguments must exit non-zero."""
    for args in ([], ["nosuch"], ["info", "extra"], ["pieces", "x"], ["tree", "x"], ["magnet", "x"], ["filemap", "x"], ["compact", "x"], ["summary", "x"]):
        r = subprocess.run([BIN] + args, capture_output=True, text=True, timeout=30)
        assert r.returncode != 0, f"expected failure for {args}"


def test_pieces_detects_corrupted_real_file():
    """Mutating a byte in c.txt must flip at least one piece's ok to false without affecting a.txt's pieces."""
    target = os.path.join(FILES_DIR, "c.txt")
    with open(target, "rb") as f:
        original = f.read()
    try:
        mutated = bytearray(original)
        mutated[0] ^= 0xFF
        with open(target, "wb") as f:
            f.write(bytes(mutated))
        run("pieces")
        data = read_json(f"{OUT}/pieces.json")
        assert any(p["ok"] is False for p in data), "no piece reported failure after mutation"
    finally:
        with open(target, "wb") as f:
            f.write(original)
        run("pieces")


def test_binary_performs_no_network_syscalls():
    """Traced under strace, btinspect must not perform any AF_INET/AF_INET6 socket or connect syscalls while running info, pieces, magnet, tree, and extract."""
    probe = subprocess.run(["strace", "-V"], capture_output=True, text=True)
    assert probe.returncode == 0, "strace must be available in the test environment"
    log = "/tmp/btinspect_strace.log"
    cmds = [["info"], ["pieces"], ["magnet"], ["tree"], ["filemap"], ["compact"], ["summary"], ["extract", "0", "1"]]
    for args in cmds:
        if os.path.exists(log):
            os.remove(log)
        r = subprocess.run(
            ["strace", "-f", "-e", "trace=%network", "-o", log, BIN, *args],
            capture_output=True, text=True, timeout=60,
        )
        assert r.returncode == 0, f"btinspect {args} failed under strace: {r.stderr}"
        with open(log) as f:
            trace = f.read()
        for line in trace.splitlines():
            if "socket(AF_INET" in line:
                raise AssertionError(f"btinspect {args} opened an INET socket: {line}")
            if "connect(" in line and ("AF_INET" in line or "sin_family" in line or "sin6_family" in line):
                raise AssertionError(f"btinspect {args} called connect() on INET: {line}")
            if "sendto(" in line and ("AF_INET" in line or "sin_family" in line or "sin6_family" in line):
                raise AssertionError(f"btinspect {args} called sendto() on INET: {line}")


def test_filemap_coverage_and_lengths():
    """filemap.json must have one entry per piece with correct lengths, and segments must sum to each piece length."""
    data = read_json(f"{OUT}/filemap.json")
    _, _, info, _ = load_torrent()
    plen = info.get(b"piece length")
    stream = concatenated_stream_with_padding()
    num_pieces = len(info.get(b"pieces")) // 20
    assert len(data) == num_pieces
    for i, pm in enumerate(data):
        assert pm["index"] == i
        expected_len = min(plen, len(stream) - i * plen)
        assert pm["length"] == expected_len
        seg_total = sum(s["length"] for s in pm["segments"])
        assert seg_total == pm["length"], f"piece {i} segments sum to {seg_total}, expected {pm['length']}"


def test_filemap_cross_boundary_segments():
    """Pieces spanning multiple files must report correct segments with accurate file offsets and padding flags."""
    data = read_json(f"{OUT}/filemap.json")
    recs = file_records()
    _, _, info, _ = load_torrent()
    plen = info.get(b"piece length")
    file_starts = []
    pos = 0
    for _path, length, _is_pad in recs:
        file_starts.append(pos)
        pos += length
    for pi, pm in enumerate(data):
        p_start = pi * plen
        p_end = p_start + pm["length"]
        expected_segments = []
        for fi, (path, length, is_pad) in enumerate(recs):
            f_start = file_starts[fi]
            f_end = f_start + length
            o_start = max(p_start, f_start)
            o_end = min(p_end, f_end)
            if o_start < o_end:
                expected_segments.append({
                    "path": "/".join(path),
                    "file_offset": o_start - f_start,
                    "length": o_end - o_start,
                    "padding": is_pad,
                })
        assert len(pm["segments"]) == len(expected_segments), f"piece {pi}: expected {len(expected_segments)} segments, got {len(pm['segments'])}"
        for got, exp in zip(pm["segments"], expected_segments):
            assert got["path"] == exp["path"], f"piece {pi}: wrong path"
            assert got["file_offset"] == exp["file_offset"], f"piece {pi}: wrong file_offset for {exp['path']}"
            assert got["length"] == exp["length"], f"piece {pi}: wrong length for {exp['path']}"
            assert got["padding"] == exp["padding"], f"piece {pi}: wrong padding for {exp['path']}"


def test_filemap_field_order():
    """filemap entries must have index, length, segments in order; segments must have path, file_offset, length, padding in order."""
    raw = read_text(f"{OUT}/filemap.json")
    assert raw.index('"index"') < raw.index('"length"') < raw.index('"segments"')
    seg_start = raw.index('"segments"')
    seg_section = raw[seg_start:]
    assert (seg_section.index('"path"') < seg_section.index('"file_offset"')
            < seg_section.index('"length"') < seg_section.index('"padding"')), \
        "segment fields must be path, file_offset, length, padding"


def test_compact_file_size():
    """compact.bin must have exactly preamble + header + bitfield + file entries + merkle root bytes."""
    data = read_binary(f"{OUT}/compact.bin")
    recs = [r for r in file_records() if not r[2]]
    _, _, info, _ = load_torrent()
    num_pieces = len(info.get(b"pieces")) // 20
    bf_len = (num_pieces + 7) // 8
    file_entries_len = sum(4 + 2 + len("/".join(r[0]).encode()) for r in recs)
    expected = 4 + 32 + bf_len + file_entries_len + 20
    assert len(data) == expected, f"expected {expected} bytes, got {len(data)}"


def test_compact_header_info_hash():
    """Bytes 4 through 23 of compact.bin must be the raw SHA1 digest of the info dict, not hex."""
    data = read_binary(f"{OUT}/compact.bin")
    _, _, _, info_raw = load_torrent()
    expected_hash = hashlib.sha1(info_raw).digest()
    assert data[4:24] == expected_hash


def test_compact_header_integers():
    """Header integers at offsets 24-36 must be big-endian encoded total_length, piece_length, num_pieces, num_files."""
    data = read_binary(f"{OUT}/compact.bin")
    _, _, info, _ = load_torrent()
    recs = [r for r in file_records() if not r[2]]
    total_length = sum(r[1] for r in recs)
    piece_length = info.get(b"piece length")
    num_pieces = len(info.get(b"pieces")) // 20
    num_files = len(recs)
    tl, pl = struct.unpack(">II", data[24:32])
    np, nf = struct.unpack(">HH", data[32:36])
    assert tl == total_length
    assert pl == piece_length
    assert np == num_pieces
    assert nf == num_files


def test_compact_bitfield_pristine():
    """On pristine data all pieces pass, so the bitfield must have the correct bits set and spare bits zero."""
    data = read_binary(f"{OUT}/compact.bin")
    _, _, info, _ = load_torrent()
    num_pieces = len(info.get(b"pieces")) // 20
    bf_len = (num_pieces + 7) // 8
    bitfield = data[36:36 + bf_len]
    for i in range(num_pieces):
        byte_idx = i // 8
        bit_idx = 7 - (i % 8)
        assert (bitfield[byte_idx] >> bit_idx) & 1 == 1, f"piece {i} should be set"
    spare = bf_len * 8 - num_pieces
    if spare > 0:
        mask = (1 << spare) - 1
        assert bitfield[-1] & mask == 0, "spare bits must be zero"


def test_compact_file_entries():
    """Per-file entries must encode each non-padding file's length and path in big-endian binary."""
    data = read_binary(f"{OUT}/compact.bin")
    _, _, info, _ = load_torrent()
    num_pieces = len(info.get(b"pieces")) // 20
    bf_len = (num_pieces + 7) // 8
    offset = 36 + bf_len
    recs = [r for r in file_records() if not r[2]]
    for path, length, _ in recs:
        path_str = "/".join(path)
        path_bytes = path_str.encode("utf-8")
        file_len = struct.unpack(">I", data[offset:offset + 4])[0]
        assert file_len == length, f"wrong file length for {path_str}"
        path_len = struct.unpack(">H", data[offset + 4:offset + 6])[0]
        assert path_len == len(path_bytes), f"wrong path length for {path_str}"
        actual_path = data[offset + 6:offset + 6 + path_len].decode("utf-8")
        assert actual_path == path_str, f"wrong path: {actual_path}"
        offset += 4 + 2 + path_len


def test_compact_preamble():
    """compact.bin must start with the BT signature, version one, and correct flags byte."""
    data = read_binary(f"{OUT}/compact.bin")
    assert data[0] == 0x42, "byte 0 must be 0x42 (B)"
    assert data[1] == 0x54, "byte 1 must be 0x54 (T)"
    assert data[2] == 0x01, "byte 2 must be version 0x01"
    flags = data[3]
    assert flags & 0x80 != 0, "bit 7 must be set when all pieces verify"
    has_padding = any(r[2] for r in file_records())
    if has_padding:
        assert flags & 0x40 != 0, "bit 6 must be set when padding files exist"
    assert flags & 0x3F == 0, "reserved flag bits must be zero"


def test_compact_flags_after_corruption():
    """After corrupting a data file, the all-pieces-valid flag in the preamble must be zero."""
    target = os.path.join(FILES_DIR, "c.txt")
    with open(target, "rb") as f:
        original = f.read()
    try:
        mutated = bytearray(original)
        mutated[0] ^= 0xFF
        with open(target, "wb") as f:
            f.write(bytes(mutated))
        run("compact")
        data = read_binary(f"{OUT}/compact.bin")
        flags = data[3]
        assert flags & 0x80 == 0, "bit 7 must be zero when not all pieces verify"
        assert flags & 0x40 != 0, "bit 6 must still be set (padding files exist)"
        assert flags & 0x3F == 0, "reserved flag bits must be zero"
    finally:
        with open(target, "wb") as f:
            f.write(original)
        run("compact")


def test_compact_merkle_trailer():
    """The last 20 bytes of compact.bin must be the raw Merkle root hash."""
    data = read_binary(f"{OUT}/compact.bin")
    root_hex, _, _ = expected_merkle()
    expected_root = bytes.fromhex(root_hex)
    assert data[-20:] == expected_root


def test_summary_magic_and_crc32():
    """summary.bin must be 35 bytes, start with BTSM magic, and hold CRC32 of the raw info dict bytes."""
    data = read_binary(f"{OUT}/summary.bin")
    assert len(data) == 35, f"expected 35 bytes, got {len(data)}"
    assert data[0:4] == b"BTSM", "magic must be BTSM"
    _, _, _, info_raw = load_torrent()
    expected_crc = zlib.crc32(info_raw) & 0xFFFFFFFF
    actual_crc = struct.unpack(">I", data[4:8])[0]
    assert actual_crc == expected_crc, f"CRC32 mismatch: expected {expected_crc:#010x}, got {actual_crc:#010x}"


def test_summary_padding_and_crossings():
    """summary.bin must encode total padding bytes and the count of pieces spanning multiple files."""
    data = read_binary(f"{OUT}/summary.bin")
    recs = file_records()
    expected_padding = sum(r[1] for r in recs if r[2])
    actual_padding = struct.unpack(">I", data[8:12])[0]
    assert actual_padding == expected_padding
    _, _, info, _ = load_torrent()
    plen = info.get(b"piece length")
    stream_len = sum(r[1] for r in recs)
    num_pieces = len(info.get(b"pieces")) // 20
    crossings = 0
    for pi in range(num_pieces):
        p_start = pi * plen
        p_end = min(p_start + plen, stream_len)
        f_off = 0
        file_count = 0
        for _, length, _ in recs:
            f_end = f_off + length
            if max(p_start, f_off) < min(p_end, f_end):
                file_count += 1
            f_off = f_end
        if file_count > 1:
            crossings += 1
    actual_crossings = struct.unpack(">H", data[12:14])[0]
    assert actual_crossings == crossings


def test_summary_tier_count_and_chained_hash():
    """summary.bin byte 14 must hold the announce-list tier count and bytes 15-34 the chained SHA1 hash."""
    data = read_binary(f"{OUT}/summary.bin")
    _, root_od, _, info_raw = load_torrent()
    al = root_od.get(b"announce-list")
    expected_tiers = len(al) if al is not None else 0
    assert data[14] == expected_tiers, f"tier count: expected {expected_tiers}, got {data[14]}"
    merkle_hex, _, _ = expected_merkle()
    merkle_raw = bytes.fromhex(merkle_hex)
    info_hash_raw = hashlib.sha1(info_raw).digest()
    expected_chain = hashlib.sha1(merkle_raw + info_hash_raw).digest()
    assert data[15:35] == expected_chain


def test_trackers_announce_only_fallback():
    """When announce-list is absent, trackers must come from the single announce value."""
    with open(TORRENT, "rb") as f:
        orig_data = f.read()
    _, root, _, _ = load_torrent()
    vs, ve = root.range(b"info")
    info_raw = orig_data[vs:ve]
    solo_url = b"http://solo-tracker.example.org/announce"
    new_torrent = b"d"
    new_torrent += str(len(b"announce")).encode() + b":" + b"announce"
    new_torrent += str(len(solo_url)).encode() + b":" + solo_url
    new_torrent += str(len(b"info")).encode() + b":" + b"info"
    new_torrent += info_raw
    new_torrent += b"e"
    try:
        with open(TORRENT, "wb") as f:
            f.write(new_torrent)
        run("info")
        data = read_json(f"{OUT}/info.json")
        assert data["trackers"] == [solo_url.decode()], \
            "trackers should contain only the announce URL when announce-list is absent"
    finally:
        with open(TORRENT, "wb") as f:
            f.write(orig_data)
        run("info")
