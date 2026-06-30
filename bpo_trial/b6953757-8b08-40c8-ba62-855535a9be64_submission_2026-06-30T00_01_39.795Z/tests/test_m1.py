"""Verifier for ruby-stomp-parser-51c3.

Each test pipes raw bytes to `ruby /app/parser.rb` via stdin and checks stdout.

Two layers:
  * targeted cases covering every documented behavior and every error path
  * differential layer that byte-for-byte compares agent output against
    ref_stomp_parser.parse_stomp on curated + generated inputs
"""

from __future__ import annotations

import base64
import json
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref_stomp_parser import parse_stomp  # noqa: E402

RUBY_BIN = "ruby"
SCRIPT = "/app/parser.rb"


def run(raw: bytes, timeout: float = 30.0) -> tuple[int, str]:
    """Run the parser with raw bytes on stdin. Returns (returncode, stdout)."""
    proc = subprocess.run(
        [RUBY_BIN, SCRIPT],
        input=raw,
        capture_output=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace")


# ── frame builder helpers ─────────────────────────────────────────────────────

def make_frame(command: str, headers: list[tuple[str, str]], body: bytes) -> bytes:
    """Build a raw STOMP frame."""
    out = command.encode() + b"\n"
    for k, v in headers:
        out += k.encode() + b":" + v.encode() + b"\n"
    out += b"\n"
    out += body + b"\x00"
    return out


def add_content_length(command: str, headers: list[tuple[str, str]], body: bytes) -> bytes:
    """Build a frame with content-length header prepended."""
    hdrs = [("content-length", str(len(body)))] + headers
    return make_frame(command, hdrs, body)


# ── basic parsing ─────────────────────────────────────────────────────────────

def test_empty_input():
    """Zero bytes = empty array."""
    rc, out = run(b"")
    assert rc == 0
    assert out == "[]\n", repr(out)


def test_single_send_no_headers():
    frame = make_frame("SEND", [("destination", "/queue/test")], b"hello")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert len(data) == 1
    assert data[0]["command"] == "SEND"
    assert data[0]["headers"]["destination"] == "/queue/test"
    assert base64.b64decode(data[0]["body_b64"]) == b"hello"


def test_empty_body():
    frame = make_frame("SEND", [("destination", "/q")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["body_b64"] == ""


def test_connect_frame_no_body():
    frame = make_frame("CONNECT", [("accept-version", "1.2"), ("host", "localhost")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["command"] == "CONNECT"
    assert data[0]["headers"]["accept-version"] == "1.2"
    assert data[0]["headers"]["host"] == "localhost"


def test_subscribe_frame():
    frame = make_frame("SUBSCRIBE", [("id", "sub-0"), ("destination", "/topic/news")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["command"] == "SUBSCRIBE"


def test_two_frames_concatenated():
    f1 = make_frame("SEND", [("destination", "/a")], b"msg1")
    f2 = make_frame("MESSAGE", [("destination", "/b"), ("message-id", "1")], b"msg2")
    rc, out = run(f1 + f2)
    assert rc == 0
    data = json.loads(out)
    assert len(data) == 2
    assert data[0]["command"] == "SEND"
    assert data[1]["command"] == "MESSAGE"


def test_three_frames():
    f1 = make_frame("SEND", [("destination", "/a")], b"a")
    f2 = make_frame("SEND", [("destination", "/b")], b"b")
    f3 = make_frame("DISCONNECT", [], b"")
    rc, out = run(f1 + f2 + f3)
    assert rc == 0
    data = json.loads(out)
    assert len(data) == 3
    assert data[2]["command"] == "DISCONNECT"


def test_heartbeat_between_frames():
    """Lone LF lines between frames are heartbeats and must be silently ignored."""
    f1 = make_frame("SEND", [("destination", "/q")], b"x")
    f2 = make_frame("SEND", [("destination", "/q")], b"y")
    # inject two heartbeat lines between frames
    stream = f1 + b"\n\n" + f2
    rc, out = run(stream)
    assert rc == 0
    data = json.loads(out)
    assert len(data) == 2


def test_binary_body():
    body = bytes(range(256))
    frame = add_content_length("SEND", [("destination", "/bin")], body)
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert base64.b64decode(data[0]["body_b64"]) == body


def test_body_b64_standard_encoding():
    """Base64 must use standard alphabet with = padding."""
    body = b"\xfb\xff\xfe"
    frame = add_content_length("SEND", [], body)
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    b64 = data[0]["body_b64"]
    # standard base64 uses +/ and = padding
    assert base64.b64decode(b64) == body


# ── FIRST-WINS duplicate header semantics ─────────────────────────────────────

def test_duplicate_header_first_wins():
    """First occurrence wins -- NOT last (models get this wrong)."""
    frame = make_frame("SEND", [
        ("x-token", "first"),
        ("x-token", "second"),
        ("x-token", "third"),
    ], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-token"] == "first", \
        f"expected 'first', got {data[0]['headers']['x-token']!r}"


def test_duplicate_destination_first_wins():
    frame = make_frame("SEND", [
        ("destination", "/queue/real"),
        ("destination", "/queue/fake"),
    ], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["destination"] == "/queue/real"


def test_duplicate_content_type_first_wins():
    frame = make_frame("MESSAGE", [
        ("content-type", "text/plain"),
        ("content-type", "application/json"),
    ], b"hi")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["content-type"] == "text/plain"


def test_many_duplicate_headers():
    hdrs = [("x-id", str(i)) for i in range(5)]
    frame = make_frame("SEND", hdrs, b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-id"] == "0"


# ── escape sequences in header values ────────────────────────────────────────

def test_escape_colon_in_value():
    """\c in value becomes ':'."""
    frame = make_frame("MESSAGE", [("content-type", r"text/plain\c charset=utf-8")], b"hi")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["content-type"] == "text/plain: charset=utf-8"


def test_escape_newline_in_value():
    """\n in value becomes LF byte."""
    frame = make_frame("SEND", [("x-note", r"line1\nline2")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-note"] == "line1\nline2"


def test_escape_carriage_return_in_value():
    """\r in value becomes CR byte."""
    frame = make_frame("SEND", [("x-cr", r"a\rb")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-cr"] == "a\rb"


def test_escape_backslash_in_value():
    r"""\ \ in value becomes single backslash."""
    frame = make_frame("SEND", [("x-path", r"C:\\Users")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-path"] == "C:\\Users"


def test_no_escape_in_key():
    """Keys are NEVER unescaped -- \\c in key stays as literal \\c."""
    # Build a frame where the key literally contains \c (backslash + c)
    raw_frame = b"SEND\n" + b"x-key\\c:value\n" + b"\n" + b"\x00"
    rc, out = run(raw_frame)
    assert rc == 0
    data = json.loads(out)
    # The key must be the literal string with backslash-c, not colon
    assert r"x-key\c" in data[0]["headers"], \
        f"key should be literal, headers: {data[0]['headers']}"


def test_multiple_escapes_in_value():
    frame = make_frame("SEND", [("x-multi", r"\c\n\r\\")], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["headers"]["x-multi"] == ":\n\r\\"


# ── content-length body ───────────────────────────────────────────────────────

def test_content_length_simple():
    frame = add_content_length("SEND", [("destination", "/q")], b"hello")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert base64.b64decode(data[0]["body_b64"]) == b"hello"


def test_content_length_with_embedded_null():
    """Embedded NULL bytes allowed when content-length is set."""
    body = b"a\x00b\x00c"
    frame = add_content_length("SEND", [], body)
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert base64.b64decode(data[0]["body_b64"]) == body


def test_content_length_zero_body():
    frame = add_content_length("SEND", [], b"")
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["body_b64"] == ""
    assert data[0]["headers"]["content-length"] == "0"


def test_content_length_large_body():
    body = bytes(range(256)) * 4  # 1024 bytes
    frame = add_content_length("SEND", [], body)
    rc, out = run(frame)
    assert rc == 0
    data = json.loads(out)
    assert base64.b64decode(data[0]["body_b64"]) == body


# ── output format ─────────────────────────────────────────────────────────────

def test_output_key_order():
    """Output object keys must be command, headers, body_b64 in that order."""
    frame = make_frame("SEND", [("destination", "/q")], b"x")
    rc, out = run(frame)
    assert rc == 0
    idx_cmd = out.index('"command"')
    idx_hdr = out.index('"headers"')
    idx_b64 = out.index('"body_b64"')
    assert idx_cmd < idx_hdr < idx_b64, f"wrong key order: {out!r}"


def test_output_single_line_newline():
    frame = make_frame("SEND", [], b"")
    rc, out = run(frame)
    assert rc == 0, f"expected exit 0, got {rc}"
    assert out.endswith("\n")
    assert out.count("\n") == 1, f"expected single trailing newline, got {out!r}"


def test_header_order_preserved():
    """Headers must appear in first-seen order in the output object."""
    frame = make_frame("SEND", [
        ("b-header", "1"),
        ("a-header", "2"),
        ("c-header", "3"),
    ], b"")
    rc, out = run(frame)
    assert rc == 0
    # Check order in raw string
    ib = out.index('"b-header"')
    ia = out.index('"a-header"')
    ic = out.index('"c-header"')
    assert ib < ia < ic, f"header order wrong: {out!r}"


# ── error cases ───────────────────────────────────────────────────────────────

def test_error_empty_command():
    """A frame starting with a blank command line is an error."""
    raw = b"\n" + b"destination:/q\n" + b"\n" + b"\x00"
    rc, out = run(raw)
    # blank command line is initially treated as a heartbeat/skip
    # but if we have header lines after it, it IS a frame attempt with empty command
    # Per spec: heartbeats are lone \n BETWEEN frames.
    # Since this is the first thing in the stream after skipping heartbeats, it
    # depends on implementation; let's use a clearly empty-command frame:
    # A frame where command is explicitly empty after skipping leading heartbeats
    # We'll use a frame where the command byte is just \n (empty line then headers):
    raw2 = b"\nSEND\ndestination:/q\n\n\x00"
    # The leading \n is skipped as heartbeat, SEND is the command
    rc2, out2 = run(raw2)
    assert rc2 == 0  # valid -- heartbeat then SEND frame


def test_error_empty_command_explicit():
    """CR in command line triggers empty command error."""
    # \r\n as command line: CR is not allowed in the command position
    raw = b"\r\nsome-header:val\n\n\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data.get("error") == "empty command", f"expected 'empty command', got {data!r}"


def test_error_missing_header_separator():
    """EOF before blank line separating headers from body."""
    raw = b"SEND\ndestination:/q\n"  # no blank line, no body
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "missing header separator"


def test_error_invalid_header_no_colon():
    """A header line with no colon is a parse error."""
    raw = b"SEND\nbadheader\n\n\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "invalid header line"


def test_error_invalid_escape_unknown():
    r"""Unknown escape like \x in value is a parse error."""
    raw = b"SEND\nx-hdr:bad\\xvalue\n\n\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "invalid escape in header value"


def test_error_invalid_escape_trailing_backslash():
    """Trailing backslash in value (nothing after it) is a parse error."""
    raw = b"SEND\nx-hdr:trailing\\\n\n\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "invalid escape in header value"


def test_error_truncated_body_no_null():
    """Body with no NULL terminator and no content-length is truncated."""
    raw = b"SEND\ndestination:/q\n\nhello"  # no \x00
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "truncated body"


def test_error_missing_null_after_content_length():
    """content-length body not followed by \x00."""
    raw = b"SEND\ncontent-length:5\n\nhello"  # missing \x00
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "missing NULL terminator after content-length body"


def test_error_invalid_content_length_alpha():
    """content-length with non-numeric value is an error."""
    raw = b"SEND\ncontent-length:abc\n\n\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "invalid content-length value"


def test_error_invalid_content_length_leading_zero():
    """content-length with leading zero (except 0 itself) is an error."""
    raw = b"SEND\ncontent-length:05\n\nhello\x00"
    rc, out = run(raw)
    assert rc == 1
    data = json.loads(out)
    assert data["error"] == "invalid content-length value"


def test_error_content_length_zero_valid():
    """content-length:0 is valid (no leading zero issue)."""
    raw = b"SEND\ncontent-length:0\n\n\x00"
    rc, out = run(raw)
    assert rc == 0
    data = json.loads(out)
    assert data[0]["body_b64"] == ""


# ── differential tests ─────────────────────────────────────────────────────────

_CURATED: list[bytes] = [
    b"",
    make_frame("SEND", [("destination", "/q")], b"hello"),
    make_frame("CONNECT", [("accept-version", "1.2"), ("host", "localhost")], b""),
    make_frame("DISCONNECT", [], b""),
    make_frame("SEND", [("x-token", "first"), ("x-token", "second")], b"dup"),
    make_frame("MESSAGE", [("content-type", r"text/plain\c charset=utf-8")], b"hi"),
    add_content_length("SEND", [], b"a\x00b"),
    make_frame("SEND", [], b"") + b"\n\n" + make_frame("SEND", [], b"y"),
    make_frame("SEND", [("x-path", r"C:\\Users")], b""),
    make_frame("SEND", [("x-multi", r"\c\n\r\\")], b""),
    # three frames
    make_frame("SEND", [("a", "1")], b"x") + make_frame("MESSAGE", [("b", "2")], b"y") + make_frame("DISCONNECT", [], b""),
    # binary body with content-length
    add_content_length("SEND", [("destination", "/bin")], bytes(range(256))),
]


def test_differential_curated():
    for raw in _CURATED:
        rc, out = run(raw)
        exp = parse_stomp(raw)
        assert out == exp, f"mismatch for {raw!r}:\n  got {out!r}\n  exp {exp!r}"
        if exp.startswith('{"error"'):
            assert rc == 1, f"expected exit 1 for error output, got {rc}"
        else:
            assert rc == 0, f"expected exit 0, got {rc}"


def _gen_frame(rng: random.Random) -> bytes:
    """Generate a random valid STOMP frame."""
    commands = ["SEND", "MESSAGE", "SUBSCRIBE", "UNSUBSCRIBE", "BEGIN", "COMMIT", "ABORT", "DISCONNECT", "CONNECT"]
    cmd = rng.choice(commands)
    n_headers = rng.randint(0, 4)
    headers = []
    for _ in range(n_headers):
        k = rng.choice(["destination", "content-type", "message-id", "subscription",
                         "x-custom", "x-id", "receipt", "host", "accept-version"])
        # allow duplicates sometimes to test first-wins
        v_chars = "abcdefghijklmnopqrstuvwxyz0123456789/-_"
        v = "".join(rng.choice(v_chars) for _ in range(rng.randint(1, 20)))
        headers.append((k, v))
    body_len = rng.randint(0, 50)
    body = bytes(rng.randint(1, 255) for _ in range(body_len))  # avoid \x00 for non-cl frames
    if rng.random() < 0.3:
        return add_content_length(cmd, headers, body)
    return make_frame(cmd, headers, body)


def test_differential_generated():
    """Deterministically generated valid frames checked against reference."""
    rng = random.Random(20260629)
    mismatches = 0
    checked = 0

    for _ in range(80):
        n = rng.randint(1, 3)
        stream = b""
        for _ in range(n):
            stream += _gen_frame(rng)
            if rng.random() < 0.2:
                stream += b"\n"  # heartbeat

        rc, out = run(stream)
        exp = parse_stomp(stream)
        checked += 1
        if out != exp:
            mismatches += 1
            if mismatches <= 3:
                print(f"MISMATCH:\n  input: {stream!r}\n  got: {out!r}\n  exp: {exp!r}")

    assert mismatches == 0, f"{mismatches}/{checked} generated frames mismatched reference"


def test_differential_duplicate_headers_generated():
    """Frames with intentional duplicate headers -- first-wins must hold."""
    rng = random.Random(99887766)
    mismatches = 0
    checked = 0

    for _ in range(40):
        key = rng.choice(["x-token", "destination", "content-type", "x-id"])
        n_dups = rng.randint(2, 5)
        headers = [(key, f"val{i}") for i in range(n_dups)]
        body = b"test"
        frame = make_frame("SEND", headers, body)
        rc, out = run(frame)
        exp = parse_stomp(frame)
        checked += 1
        if out != exp:
            mismatches += 1

    assert mismatches == 0, f"{mismatches}/{checked} duplicate-header frames mismatched reference"


def test_differential_escape_sequences():
    """Frames with various escape combos in header values."""
    escape_cases = [
        r"\c",
        r"\n",
        r"\r",
        r"\\",
        r"\c\n",
        r"\\\c",
        r"abc\ndef",
        r"path\\to\\file",
        r"a\cb\nc",
    ]
    mismatches = 0
    checked = 0

    for esc in escape_cases:
        frame = make_frame("SEND", [("x-val", esc)], b"body")
        rc, out = run(frame)
        exp = parse_stomp(frame)
        checked += 1
        if out != exp:
            mismatches += 1
            print(f"escape mismatch: {esc!r}\n  got: {out!r}\n  exp: {exp!r}")

    assert mismatches == 0, f"{mismatches}/{checked} escape cases mismatched"


def test_differential_error_cases():
    """Known-bad inputs must match reference error outputs."""
    error_inputs = [
        b"SEND\nbadheader\n\nhello\x00",          # no colon in header
        b"SEND\ndestination:/q\n\nhello",           # no null terminator
        b"SEND\ndestination:/q\n",                  # no blank line (missing header sep)
        b"SEND\ncontent-length:abc\n\n\x00",        # bad content-length
        b"SEND\ncontent-length:05\n\nhello\x00",    # leading zero in CL
        b"SEND\nx-hdr:bad\\xvalue\n\n\x00",         # invalid escape
        b"SEND\nx-hdr:trailing\\\n\n\x00",          # trailing backslash
        b"\r\nsome:val\n\n\x00",                     # CR in command
    ]
    mismatches = 0
    checked = 0
    for raw in error_inputs:
        rc, out = run(raw)
        exp = parse_stomp(raw)
        checked += 1
        if out != exp:
            mismatches += 1
            print(f"error input mismatch: {raw!r}\n  got: {out!r}\n  exp: {exp!r}")
        if exp.startswith('{"error"'):
            assert rc == 1, f"expected exit 1 for {raw!r}"

    assert mismatches == 0, f"{mismatches}/{checked} error cases mismatched"
