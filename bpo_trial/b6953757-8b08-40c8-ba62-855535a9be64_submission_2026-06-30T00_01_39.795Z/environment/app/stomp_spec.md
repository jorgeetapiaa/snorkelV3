# STOMP 1.2 Frame Parser — Binding Specification

This document defines the exact behavior of `/app/parser.rb`. The grader does a byte-for-byte
match on stdout, so follow every rule precisely.

---

## Input

Raw bytes read from stdin. May contain one or more concatenated STOMP 1.2 frames.
Empty stdin (zero bytes) produces `[]` on stdout and exits 0.

---

## Output

On success:
```
[{"command":"SEND","headers":{"destination":"/queue/a"},"body_b64":"aGVsbG8="}]
```

One JSON array, no pretty-printing, followed by exactly one newline. Exit code 0.

On error:
```
{"error":"<reason>"}
```

Followed by exactly one newline. Exit code 1.

---

## Frame Structure

A STOMP 1.2 frame is:

```
COMMAND\n
(header-line\n)*
\n
body\0
```

- `COMMAND` is an ASCII uppercase word, terminated by `\n` (LF). No CR before the LF; a lone `\r\n` line in the command position is an error.
- Zero or more header lines follow, each terminated by `\n`.
- A blank line (`\n` alone) separates the header section from the body.
- The body is terminated by a NULL byte (`\x00`).
- Between frames, one or more heartbeat lines (a line containing only `\n`) may appear and must be silently ignored.

---

## Header Lines

Each header line has the form:

```
key:value\n
```

- The key is everything before the **first** colon.
- The value is everything after that colon up to (but not including) the `\n`.
- A header line with no colon at all is a parse error: `{"error":"invalid header line"}`.
- Keys are taken literally -- no escape processing on keys.
- Values are processed for escape sequences (see below).
- Leading/trailing whitespace in keys and values is significant -- do NOT strip it.

### Duplicate headers -- FIRST wins

If the same key appears more than once in a single frame, the **first** occurrence is used and
all subsequent ones are discarded. This is the opposite of HTTP.

---

## Escape Sequences in Header Values

Escape sequences apply only to header **values**. Keys are never unescaped.

| Sequence | Meaning |
|----------|---------|
| `\r`     | carriage return (0x0D) |
| `\n`     | line feed (0x0A) |
| `\c`     | colon (0x3A) |
| `\\`     | backslash (0x5C) |

Any other backslash sequence (e.g. `\x`, `\t`) is a parse error:
`{"error":"invalid escape in header value"}`.

A backslash at the very end of the value (before `\n`) with no following character is also
a parse error: `{"error":"invalid escape in header value"}`.

---

## Body Extraction

### Without content-length

The body is all bytes from the start of the body section up to (but not including) the first
`\x00` byte encountered. The `\x00` is consumed.

### With content-length

If the frame headers contain `content-length`, its value must be a non-negative decimal integer
(no leading zeros, except `0` itself). The body is exactly that many bytes starting from the
body section start. A `\x00` byte must immediately follow those bytes; if not, it is an error:
`{"error":"missing NULL terminator after content-length body"}`.

If `content-length` is present but its value is not a valid non-negative decimal integer,
it is a parse error: `{"error":"invalid content-length value"}`.

Because `content-length` controls body length, embedded `\x00` bytes inside the body are
allowed and preserved.

---

## Output Object Format

Each frame becomes a JSON object with exactly three keys in this order:

```json
{"command":"SEND","headers":{"key":"value"},"body_b64":"<base64>"}
```

- `command`: the command string verbatim.
- `headers`: an object with string keys and string values, in the order first seen (duplicates dropped).
- `body_b64`: the body bytes encoded as standard Base64 (RFC 4648, with `=` padding, no line breaks).

---

## Error Cases

Errors abort processing of the entire stream. Return a single JSON error object and exit 1.

In priority order:

1. `{"error":"empty command"}` -- a frame whose command line is blank (just `\n`).
2. `{"error":"missing header separator"}` -- EOF reached while reading headers (no blank line found).
3. `{"error":"invalid header line"}` -- a header line with no colon.
4. `{"error":"invalid escape in header value"}` -- unknown backslash escape or trailing backslash.
5. `{"error":"invalid content-length value"}` -- `content-length` header value is not a valid non-negative integer.
6. `{"error":"missing NULL terminator after content-length body"}` -- body bytes read but no `\x00` follows.
7. `{"error":"truncated body"}` -- EOF before `\x00` (no content-length case).

---

## Notes

- The parser must handle binary bodies (arbitrary bytes) correctly via base64 output.
- Heartbeat frames (a lone `\n` between frames) must be ignored, not returned as frames.
- The NULL terminator (`\x00`) is consumed and never appears in the body.

---

## Examples

### SEND frame with one header

Input bytes:
```
SEND\n
destination:/queue/hello\n
\n
Hello world\x00
```

Output:
```json
[{"command":"SEND","headers":{"destination":"/queue/hello"},"body_b64":"SGVsbG8gd29ybGQ="}]
```

### Duplicate headers (first wins)

Input bytes:
```
SEND\n
x-token:first\n
x-token:second\n
\n
\x00
```

Output:
```json
[{"command":"SEND","headers":{"x-token":"first"},"body_b64":""}]
```

### Escape in value

Input bytes:
```
MESSAGE\n
content-type:text/plain\c charset=utf-8\n
\n
hi\x00
```

The `\c` in the value decodes to `:`, so `content-type` = `text/plain: charset=utf-8`.

Output:
```json
[{"command":"MESSAGE","headers":{"content-type":"text/plain: charset=utf-8"},"body_b64":"aGk="}]
```

### content-length with embedded NULL

Input bytes (body is `a\x00b`, 3 bytes):
```
SEND\n
content-length:3\n
\n
a\x00b\x00
```

Output:
```json
[{"command":"SEND","headers":{"content-length":"3"},"body_b64":"YQBi"}]
```
