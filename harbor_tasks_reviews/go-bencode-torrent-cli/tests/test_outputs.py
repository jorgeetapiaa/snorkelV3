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


def compute_seek(logical_offset):
    """Return (physical_offset, file_path, file_offset, piece_index, piece_offset) for a logical offset."""
    _, _, info, _ = load_torrent()
    piece_len = info.get(b"piece length")
    recs = file_records()
    log_pos = 0
    phys_pos = 0
    for path, length, is_pad in recs:
        if not is_pad:
            if log_pos + length > logical_offset:
                file_offset = logical_offset - log_pos
                physical_offset = phys_pos + file_offset
                piece_index = physical_offset // piece_len
                piece_offset = physical_offset % piece_len
                return physical_offset, "/".join(path), file_offset, piece_index, piece_offset
            log_pos += length
        phys_pos += length
    raise AssertionError(f"logical offset {logical_offset} not found in stream")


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
    run("seek", "300")
    run("xref")
    run("span")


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
    """For 21 pieces, the tree must pad to 32 leaves (next power of two) giving six levels."""
    data = read_json(f"{OUT}/tree.json")
    assert data["leaves"] == 21
    assert data["levels"] == 6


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


def test_extract_second_file_slice():
    """Extracting the logical payload range for the second non-padding file must match the actual file on disk."""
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
    for args in ([], ["nosuch"], ["info", "extra"], ["pieces", "x"], ["tree", "x"], ["magnet", "x"],
                 ["filemap", "x"], ["compact", "x"], ["summary", "x"], ["xref", "x"], ["span", "x"],
                 ["seek"], ["seek", "abc"], ["seek", "-1"], ["seek", "0", "extra"]):
        r = subprocess.run([BIN] + args, capture_output=True, text=True, timeout=30)
        assert r.returncode != 0, f"expected failure for {args}"


def test_pieces_detects_corrupted_real_file():
    """Mutating a byte in sub2/gamma.dat must flip at least one piece ok to false without affecting sub1/alpha.dat-only pieces."""
    target = os.path.join(FILES_DIR, "sub2", "gamma.dat")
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
        # Pieces 0-2 are entirely within sub1/alpha.dat; they must not be affected
        assert all(data[i]["ok"] is True for i in range(3)), "alpha-only pieces must not be affected"
    finally:
        with open(target, "wb") as f:
            f.write(original)
        run("pieces")


def test_binary_performs_no_network_syscalls():
    """Traced under strace, btinspect must not perform any AF_INET/AF_INET6 socket or connect syscalls while running info, pieces, magnet, tree, and extract."""
    probe = subprocess.run(["strace", "-V"], capture_output=True, text=True)
    assert probe.returncode == 0, "strace must be available in the test environment"
    log = "/tmp/btinspect_strace.log"
    cmds = [["info"], ["pieces"], ["magnet"], ["tree"], ["filemap"], ["compact"], ["summary"], ["xref"], ["span"], ["extract", "0", "1"], ["seek", "0"]]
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
    target = os.path.join(FILES_DIR, "sub2", "gamma.dat")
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
    """summary.bin must be 63 bytes, start with BTSM magic, and hold CRC32 of the raw info dict bytes."""
    data = read_binary(f"{OUT}/summary.bin")
    assert len(data) == 63, f"expected 63 bytes, got {len(data)}"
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


def test_summary_pieces_sha1():
    """summary.bin bytes 35-54 must hold the SHA1 of the raw pieces bytestring from the info dictionary."""
    data = read_binary(f"{OUT}/summary.bin")
    assert len(data) == 63, f"expected 63 bytes, got {len(data)}"
    _, _, info, _ = load_torrent()
    pieces_bytes = info.get(b"pieces")
    expected = hashlib.sha1(pieces_bytes).digest()
    assert data[35:55] == expected, "SHA1 of pieces bytestring mismatch"


def test_summary_fnv1a_footer():
    """summary.bin bytes 55-58 must hold FNV-1a 32-bit hash of piece_length(4BE)||num_pieces(2BE)||num_files(2BE)."""
    data = read_binary(f"{OUT}/summary.bin")
    assert len(data) == 63, f"expected 63 bytes, got {len(data)}"
    _, _, info, _ = load_torrent()
    piece_length = info.get(b"piece length")
    pieces_bytes = info.get(b"pieces")
    num_pieces = len(pieces_bytes) // 20
    recs = file_records()
    num_files = sum(1 for _, _, is_pad in recs if not is_pad)
    input_bytes = (
        struct.pack(">I", piece_length)
        + struct.pack(">H", num_pieces)
        + struct.pack(">H", num_files)
    )
    h = 2166136261
    for byte in input_bytes:
        h = ((h ^ byte) * 16777619) & 0xFFFFFFFF
    stored = struct.unpack_from(">I", data, 55)[0]
    assert stored == h, f"FNV-1a footer mismatch: stored={stored:#010x}, expected={h:#010x}"


def test_summary_adler32_footer():
    """summary.bin bytes 59-62 must hold Adler-32 of the raw info dict bytes with initial A=1 B=0 mod 65521."""
    data = read_binary(f"{OUT}/summary.bin")
    assert len(data) == 63, f"expected 63 bytes, got {len(data)}"
    _, _, _, info_raw = load_torrent()
    a, b = 1, 0
    for byte in info_raw:
        a = (a + byte) % 65521
        b = (b + a) % 65521
    expected = (b << 16) | a
    stored = struct.unpack_from(">I", data, 59)[0]
    assert stored == expected, f"Adler-32 mismatch: stored={stored:#010x}, expected={expected:#010x}"


def compute_xref():
    """Compute expected xref entries (first_piece, last_piece, adler32) for each non-padding file."""
    _, _, info, _ = load_torrent()
    piece_len = info.get(b"piece length")
    recs = file_records()
    entries = []
    phys_pos = 0
    for path, length, is_pad in recs:
        phys_start = phys_pos
        phys_end = phys_pos + length - 1
        if not is_pad:
            first_piece = phys_start // piece_len
            last_piece = phys_end // piece_len
            content = read_disk_file(path)
            xa, xb = 1, 0
            for byte in content:
                xa = (xa + byte) % 65521
                xb = (xb + xa) % 65521
            entries.append((first_piece, last_piece, (xb << 16) | xa))
        phys_pos += length
    return entries


def test_xref_magic_and_structure():
    """xref.bin must begin with XREF magic, report correct file and piece counts, and be exactly 8+8*N bytes."""
    data = read_binary(f"{OUT}/xref.bin")
    assert data[0:4] == b"XREF", f"magic must be XREF, got {data[0:4]!r}"
    recs = [r for r in file_records() if not r[2]]
    _, _, info, _ = load_torrent()
    num_pieces = len(info.get(b"pieces")) // 20
    n = struct.unpack(">H", data[4:6])[0]
    p = struct.unpack(">H", data[6:8])[0]
    assert n == len(recs), f"file count: expected {len(recs)}, got {n}"
    assert p == num_pieces, f"piece count: expected {num_pieces}, got {p}"
    expected_size = 8 + 8 * len(recs)
    assert len(data) == expected_size, f"expected {expected_size} bytes, got {len(data)}"


def test_xref_piece_ranges():
    """Each file's first_piece and last_piece in xref.bin must derive from its physical stream offset including padding gaps."""
    data = read_binary(f"{OUT}/xref.bin")
    entries = compute_xref()
    for i, (first_piece, last_piece, _) in enumerate(entries):
        off = 8 + i * 8
        got_first = struct.unpack(">H", data[off:off + 2])[0]
        got_last = struct.unpack(">H", data[off + 2:off + 4])[0]
        assert got_first == first_piece, f"file {i}: expected first_piece={first_piece}, got {got_first}"
        assert got_last == last_piece, f"file {i}: expected last_piece={last_piece}, got {got_last}"


def test_xref_adler32_per_file():
    """Each file's 4-byte checksum in xref.bin must equal the Adler-32 of its on-disk content."""
    data = read_binary(f"{OUT}/xref.bin")
    entries = compute_xref()
    for i, (_, _, adler) in enumerate(entries):
        off = 8 + i * 8 + 4
        stored = struct.unpack(">I", data[off:off + 4])[0]
        assert stored == adler, f"file {i}: Adler-32 mismatch: stored={stored:#010x}, expected={adler:#010x}"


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


def test_seek_mid_file_coordinates():
    """Seeking to logical offset 300 must correctly map to sub1/beta.dat with physical offset crossing the padding gap."""
    # sub1/alpha.dat: logical 0-192, physical 0-192
    # .pad/63: physical 193-255
    # sub1/beta.dat: logical 193-449, physical 256-512
    # logical 300 → file_offset=107, physical=363, piece=5 (320-383), piece_offset=43
    run("seek", "300")
    data = read_json(f"{OUT}/seek_300.json")
    assert data["logical_offset"] == 300
    assert data["file_path"] == "sub1/beta.dat"
    assert data["file_offset"] == 107
    assert data["physical_offset"] == 363
    assert data["piece_index"] == 5
    assert data["piece_offset"] == 43


def test_seek_last_byte_of_first_file():
    """Seeking to the last byte of sub1/alpha.dat must produce piece_offset=0 since physical 192 starts piece 3."""
    # alpha.dat occupies physical 0-192; piece 3 = physical 192-255
    run("seek", "192")
    data = read_json(f"{OUT}/seek_192.json")
    assert data["logical_offset"] == 192
    assert data["file_path"] == "sub1/alpha.dat"
    assert data["file_offset"] == 192
    assert data["physical_offset"] == 192
    assert data["piece_index"] == 3
    assert data["piece_offset"] == 0


def test_seek_first_byte_of_second_file():
    """Seeking to the first byte of sub1/beta.dat must skip the 63-byte padding gap in the physical offset."""
    # beta.dat starts at physical 256 (193 alpha + 63 pad)
    run("seek", "193")
    data = read_json(f"{OUT}/seek_193.json")
    assert data["logical_offset"] == 193
    assert data["file_path"] == "sub1/beta.dat"
    assert data["file_offset"] == 0
    assert data["physical_offset"] == 256
    assert data["piece_index"] == 4
    assert data["piece_offset"] == 0


def test_seek_after_multiple_padding_gaps():
    """Seeking to the start of epsilon.dat must accumulate all preceding padding in the physical offset."""
    # Physical: alpha(193)+pad63+beta(257)+pad31+gamma(128)+delta(160)+pad96+epsilon starts
    # physical start of epsilon = 193+63+257+31+128+160+96 = 928
    # logical start of epsilon  = 193+257+128+160 = 738
    run("seek", "738")
    data = read_json(f"{OUT}/seek_738.json")
    assert data["logical_offset"] == 738
    assert data["file_path"] == "epsilon.dat"
    assert data["file_offset"] == 0
    assert data["physical_offset"] == 928
    assert data["piece_index"] == 928 // 64   # = 14
    assert data["piece_offset"] == 928 % 64   # = 32


def test_seek_field_order():
    """seek output fields must appear in the order: logical_offset, physical_offset, file_path, file_offset, piece_index, piece_offset."""
    raw = read_text(f"{OUT}/seek_300.json")
    order = ['"logical_offset"', '"physical_offset"', '"file_path"', '"file_offset"', '"piece_index"', '"piece_offset"']
    indices = [raw.index(k) for k in order]
    assert indices == sorted(indices), f"seek fields out of order: {list(zip(order, indices))}"


def test_seek_out_of_bounds_exits_nonzero():
    """Seeking to the exact logical payload length or beyond must exit non-zero and not create the output file."""
    total = sum(r[1] for r in file_records() if not r[2])
    target = f"{OUT}/seek_{total}.json"
    if os.path.exists(target):
        os.remove(target)
    r = subprocess.run([BIN, "seek", str(total)], capture_output=True, text=True, timeout=30)
    assert r.returncode != 0
    assert not os.path.exists(target)


def test_seek_coordinates_derived_from_torrent():
    """The physical offset and piece coordinates for a seek must be derivable from the torrent file, not hardcoded."""
    recs = [r for r in file_records() if not r[2]]
    # Target: first byte of the last non-padding file
    last_file_logical_start = sum(r[1] for r in recs[:-1])
    run("seek", str(last_file_logical_start))
    data = read_json(f"{OUT}/seek_{last_file_logical_start}.json")
    physical, fpath, foff, pidx, poff = compute_seek(last_file_logical_start)
    assert data["logical_offset"] == last_file_logical_start
    assert data["physical_offset"] == physical
    assert data["file_path"] == fpath
    assert data["file_offset"] == foff
    assert data["piece_index"] == pidx
    assert data["piece_offset"] == poff


def test_seek_pretty_printed_output():
    """seek_*.json must be pretty printed with two-space indentation and end with a newline."""
    run("seek", "300")
    raw = read_text(f"{OUT}/seek_300.json")
    assert raw.endswith("\n"), "seek_300.json missing trailing newline"
    indented = [ln for ln in raw.split("\n") if ln.startswith(" ")]
    assert indented, "seek_300.json is not pretty printed"
    for ln in indented:
        stripped = ln.lstrip(" ")
        lead = len(ln) - len(stripped)
        assert lead % 2 == 0, f"seek_300.json non two-space indentation: {ln!r}"


def test_seek_rejects_bad_arguments():
    """seek must exit non-zero and not create an output file when offset is missing, negative, or malformed."""
    bad_args = [
        [],
        ["-1"],
        ["notanumber"],
    ]
    for args in bad_args:
        output_file = f"{OUT}/seek_{'_'.join(args) or 'missing'}.json"
        if os.path.exists(output_file):
            os.remove(output_file)
        r = subprocess.run([BIN, "seek", *args], capture_output=True, text=True, timeout=30)
        assert r.returncode != 0, f"seek {args} must exit non-zero for bad args, got 0"
        assert not os.path.exists(output_file), f"seek {args} must not create output file for bad args"


def compute_span():
    """Compute expected span entries (first_piece, last_piece, span_length, span_adler32, shared_pieces) per non-padding file."""
    _, _, info, _ = load_torrent()
    piece_len = info.get(b"piece length")
    recs = file_records()
    stream = concatenated_stream_with_padding()
    total_stream = len(stream)

    phys_positions = []
    phys_pos = 0
    for _, length, _ in recs:
        phys_positions.append(phys_pos)
        phys_pos += length

    entries = []
    for fi, (path, length, is_pad) in enumerate(recs):
        if is_pad:
            continue
        phys_start = phys_positions[fi]
        phys_end = phys_positions[fi] + length - 1
        first_piece = phys_start // piece_len
        last_piece = phys_end // piece_len

        span_length = 0
        for pi in range(first_piece, last_piece + 1):
            p_start = pi * piece_len
            p_end = min((pi + 1) * piece_len, total_stream)
            span_length += p_end - p_start

        span_start = first_piece * piece_len
        span_end = min((last_piece + 1) * piece_len, total_stream)
        a, b = 1, 0
        for byte in stream[span_start:span_end]:
            a = (a + byte) % 65521
            b = (b + a) % 65521
        span_adler32 = (b << 16) | a

        shared = 0
        for pi in range(first_piece, last_piece + 1):
            p_start = pi * piece_len
            p_end = min((pi + 1) * piece_len, total_stream)
            foff = 0
            count = 0
            for _, flen, _ in recs:
                if max(p_start, foff) < min(p_end, foff + flen):
                    count += 1
                foff += flen
            if count > 1:
                shared += 1

        entries.append((first_piece, last_piece, span_length, span_adler32, shared))
    return entries


def test_span_magic_and_structure():
    """span.bin must start with SPAN magic, report correct file and piece counts, and be exactly 12+14*N bytes."""
    data = read_binary(f"{OUT}/span.bin")
    assert data[0:4] == b"SPAN", f"magic must be SPAN, got {data[0:4]!r}"
    recs = [r for r in file_records() if not r[2]]
    _, _, info, _ = load_torrent()
    num_pieces = len(info.get(b"pieces")) // 20
    n = struct.unpack(">H", data[4:6])[0]
    p = struct.unpack(">H", data[6:8])[0]
    assert n == len(recs), f"file count: expected {len(recs)}, got {n}"
    assert p == num_pieces, f"piece count: expected {num_pieces}, got {p}"
    expected_size = 12 + 14 * len(recs)
    assert len(data) == expected_size, f"expected {expected_size} bytes, got {len(data)}"


def test_span_piece_ranges():
    """Each file's first_piece and last_piece in span.bin must derive from its physical stream offset including padding."""
    data = read_binary(f"{OUT}/span.bin")
    entries = compute_span()
    for i, (first_piece, last_piece, _, _, _) in enumerate(entries):
        off = 8 + i * 14
        got_first = struct.unpack(">H", data[off:off + 2])[0]
        got_last = struct.unpack(">H", data[off + 2:off + 4])[0]
        assert got_first == first_piece, f"file {i}: expected first_piece={first_piece}, got {got_first}"
        assert got_last == last_piece, f"file {i}: expected last_piece={last_piece}, got {got_last}"


def test_span_length():
    """span_length for each file must equal the sum of actual piece lengths for pieces first_piece through last_piece."""
    data = read_binary(f"{OUT}/span.bin")
    entries = compute_span()
    for i, (_, _, span_length, _, _) in enumerate(entries):
        off = 8 + i * 14 + 4
        stored = struct.unpack(">I", data[off:off + 4])[0]
        assert stored == span_length, f"file {i}: span_length expected {span_length}, got {stored}"


def test_span_adler32():
    """span_adler32 must equal Adler-32 of the full concatenated physical bytes of all pieces in the file's span, including padding and adjacent file bytes that share boundary pieces."""
    data = read_binary(f"{OUT}/span.bin")
    entries = compute_span()
    for i, (_, _, _, span_adler32, _) in enumerate(entries):
        off = 8 + i * 14 + 8
        stored = struct.unpack(">I", data[off:off + 4])[0]
        assert stored == span_adler32, f"file {i}: span_adler32 mismatch: stored={stored:#010x}, expected={span_adler32:#010x}"


def test_span_shared_pieces():
    """shared_pieces must equal the count of pieces within the file's span where more than one file entry (including padding) contributes bytes."""
    data = read_binary(f"{OUT}/span.bin")
    entries = compute_span()
    for i, (_, _, _, _, shared) in enumerate(entries):
        off = 8 + i * 14 + 12
        stored = struct.unpack(">H", data[off:off + 2])[0]
        assert stored == shared, f"file {i}: shared_pieces expected {shared}, got {stored}"


def test_span_global_crc32():
    """The four-byte trailer of span.bin must be the CRC32 of the entry bytes only, excluding header and trailer."""
    data = read_binary(f"{OUT}/span.bin")
    recs = [r for r in file_records() if not r[2]]
    entry_bytes = data[8:8 + len(recs) * 14]
    expected_crc = zlib.crc32(entry_bytes) & 0xFFFFFFFF
    stored_crc = struct.unpack(">I", data[-4:])[0]
    assert stored_crc == expected_crc, f"global CRC32 mismatch: stored={stored_crc:#010x}, expected={expected_crc:#010x}"


def test_span_adler32_differs_from_file_content_adler32():
    """For every non-padding file that shares at least one boundary piece, span_adler32 must differ from the per-file Adler-32 in xref.bin, proving the implementation reads the full physical span rather than just the file bytes."""
    span_data = read_binary(f"{OUT}/span.bin")
    xref_data = read_binary(f"{OUT}/xref.bin")
    entries = compute_span()
    for i, (_, _, _, span_adler32, shared) in enumerate(entries):
        if shared > 0:
            xref_adler_off = 8 + i * 8 + 4
            file_adler32 = struct.unpack(">I", xref_data[xref_adler_off:xref_adler_off + 4])[0]
            span_adler_off = 8 + i * 14 + 8
            stored_span = struct.unpack(">I", span_data[span_adler_off:span_adler_off + 4])[0]
            assert stored_span != file_adler32, (
                f"file {i}: span_adler32 must differ from file_adler32 when file shares boundary pieces "
                f"(shared={shared}), but both equal {stored_span:#010x}"
            )


def test_seek_boundary_consistency():
    """Verify seek output for offset 0 reports logical_offset=0, piece_index=0, and a valid file_path."""
    r = subprocess.run([BIN, "seek", "0"], capture_output=True, text=True, timeout=10)
    assert r.returncode == 0, f"seek 0 failed: {r.stderr}"
    data = json.load(open(f"{OUT}/seek_0.json"))
    assert data["logical_offset"] == 0, f"logical_offset must be 0 for seek 0, got {data['logical_offset']}"
    assert data["piece_index"] == 0, f"piece_index must be 0 for seek 0, got {data['piece_index']}"
    assert data["piece_offset"] == data["physical_offset"], (
        f"For the first piece, piece_offset must equal physical_offset; "
        f"got piece_offset={data['piece_offset']}, physical_offset={data['physical_offset']}"
    )
    assert "/" in data["file_path"], f"file_path must be a forward-slash path, got {data['file_path']!r}"


def test_seek_invalid_offset_exits_nonzero():
    """Verify seek exits non-zero and produces no output file when offset equals total_length."""
    info_data = json.load(open(f"{OUT}/info.json"))
    total_length = info_data["total_length"]
    out_file = f"{OUT}/seek_{total_length}.json"
    if os.path.exists(out_file):
        os.remove(out_file)
    r = subprocess.run([BIN, "seek", str(total_length)], capture_output=True, text=True, timeout=10)
    assert r.returncode != 0, (
        f"seek with offset == total_length ({total_length}) must exit non-zero"
    )
    assert not os.path.exists(out_file), (
        f"seek with invalid offset must not create output file {out_file}"
    )


def test_info_num_pieces_matches_torrent():
    """Verify info.json num_pieces equals the number of SHA-1 digests in the torrent pieces field."""
    info_data = json.load(open(f"{OUT}/info.json"))
    _, _, info, _ = load_torrent()
    expected = len(info.get(b"pieces")) // 20
    assert info_data["num_pieces"] == expected, (
        f"num_pieces={info_data['num_pieces']} must equal the piece "
        f"count from the torrent file ({expected})"
    )


def test_info_has_name_field():
    """Verify info.json contains a non-empty name field derived from the torrent."""
    info_data = json.load(open(f"{OUT}/info.json"))
    assert "name" in info_data, "info.json must contain a 'name' field"
    assert isinstance(info_data["name"], str) and info_data["name"], (
        f"info.json 'name' must be a non-empty string, got {info_data['name']!r}"
    )


def test_info_total_length_is_positive():
    """Verify info.json total_length is a positive integer."""
    info_data = json.load(open(f"{OUT}/info.json"))
    assert "total_length" in info_data, "info.json must contain a 'total_length' field"
    assert isinstance(info_data["total_length"], int), (
        f"total_length must be an integer, got {type(info_data['total_length']).__name__}"
    )
    assert info_data["total_length"] > 0, (
        f"total_length must be positive, got {info_data['total_length']}"
    )
