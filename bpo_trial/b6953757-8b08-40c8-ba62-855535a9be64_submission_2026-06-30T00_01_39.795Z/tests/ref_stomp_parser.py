"""
Reference implementation for ruby-stomp-parser-51c3.

parse_stomp(raw_bytes) -> str
  Returns the expected stdout string (JSON array + newline, or error + newline).
"""

from __future__ import annotations

import base64
import json


def _unescape_value(v: str) -> tuple[str, str | None]:
    """
    Unescape a STOMP 1.2 header value.
    Returns (unescaped_value, None) on success, or ("", error_message) on failure.
    """
    result = []
    i = 0
    while i < len(v):
        ch = v[i]
        if ch == "\\":
            if i + 1 >= len(v):
                return "", "invalid escape in header value"
            nxt = v[i + 1]
            if nxt == "r":
                result.append("\r")
            elif nxt == "n":
                result.append("\n")
            elif nxt == "c":
                result.append(":")
            elif nxt == "\\":
                result.append("\\")
            else:
                return "", "invalid escape in header value"
            i += 2
        else:
            result.append(ch)
            i += 1
    return "".join(result), None


def _err(msg: str) -> str:
    return json.dumps({"error": msg}, separators=(",", ":")) + "\n"


def parse_stomp(raw: bytes) -> str:
    """Parse concatenated STOMP 1.2 frames from raw bytes. Returns stdout string."""
    if len(raw) == 0:
        return "[]\n"

    frames = []
    pos = 0
    n = len(raw)

    while pos < n:
        # Skip heartbeat lines (lone \n between frames)
        while pos < n and raw[pos:pos+1] == b"\n":
            pos += 1
        if pos >= n:
            break

        # Read command line (up to first \n)
        nl = raw.find(b"\n", pos)
        if nl == -1:
            # no newline at all after skipping heartbeats — treat remainder as truncated
            # if there's non-newline content, it's an incomplete frame
            remainder = raw[pos:]
            if remainder:
                # It's a command without a newline — empty command or truncated
                cmd_bytes = remainder
                # check empty
                if cmd_bytes == b"":
                    return _err("empty command")
                # missing header separator (no \n after command)
                return _err("missing header separator")
            break

        cmd_bytes = raw[pos:nl]
        pos = nl + 1

        # Strip trailing CR if present (STOMP 1.2 allows \r\n EOL, but spec says
        # lone \r\n in command is an error -- per spec: no CR before LF in command)
        # Actually per spec: command terminated by \n, no CR allowed before LF in command.
        # We check: if cmd_bytes ends with \r, that's CR+LF which is OK per STOMP 1.2
        # but our spec says "No CR before the LF; a lone \r\n line in the command position is an error."
        # Interpret: a command that is ONLY \r (i.e. cmd_bytes == b"\r") is empty/error.
        # A command like "SEND\r" should be treated as "SEND" (strip trailing CR per 1.2).
        # But spec says no CR before LF in command -- so reject if CR present.
        if b"\r" in cmd_bytes:
            return _err("empty command")

        command = cmd_bytes.decode("latin-1")

        if command == "":
            return _err("empty command")

        # Read headers
        headers: dict[str, str] = {}
        header_keys_seen: set[str] = set()

        while True:
            if pos >= n:
                return _err("missing header separator")

            nl2 = raw.find(b"\n", pos)
            if nl2 == -1:
                return _err("missing header separator")

            line_bytes = raw[pos:nl2]
            pos = nl2 + 1

            if line_bytes == b"" or line_bytes == b"\r":
                # blank line = end of headers
                break

            line = line_bytes.decode("latin-1")
            # strip trailing CR
            if line.endswith("\r"):
                line = line[:-1]

            colon_pos = line.find(":")
            if colon_pos == -1:
                return _err("invalid header line")

            key = line[:colon_pos]
            raw_val = line[colon_pos + 1:]

            unescaped, err = _unescape_value(raw_val)
            if err:
                return _err(err)

            # First occurrence wins — skip if already seen
            if key not in header_keys_seen:
                headers[key] = unescaped
                header_keys_seen.add(key)

        # Determine body length
        if "content-length" in headers:
            cl_str = headers["content-length"]
            # Must be non-negative decimal, no leading zeros (except "0")
            if not cl_str.isdigit():
                return _err("invalid content-length value")
            if len(cl_str) > 1 and cl_str[0] == "0":
                return _err("invalid content-length value")
            cl = int(cl_str)
            body = raw[pos:pos + cl]
            if len(body) < cl:
                return _err("truncated body")
            pos += cl
            # Must be followed by \x00
            if pos >= n or raw[pos:pos+1] != b"\x00":
                return _err("missing NULL terminator after content-length body")
            pos += 1
        else:
            # Body ends at first \x00
            null_pos = raw.find(b"\x00", pos)
            if null_pos == -1:
                return _err("truncated body")
            body = raw[pos:null_pos]
            pos = null_pos + 1

        body_b64 = base64.b64encode(body).decode("ascii")
        frames.append({"command": command, "headers": headers, "body_b64": body_b64})

    return json.dumps(frames, separators=(",", ":")) + "\n"
