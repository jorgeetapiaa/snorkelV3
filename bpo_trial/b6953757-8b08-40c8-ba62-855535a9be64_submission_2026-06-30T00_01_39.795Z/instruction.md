i need a STOMP 1.2 frame parser in Ruby. the stub is at `/app/parser.rb` -- it outputs a placeholder and exits 1 right now. fill it in.

the binding spec is at `/app/stomp_spec.md`. that's the contract. follow it exactly -- output is graded byte-for-byte.

**input**

raw STOMP 1.2 frame bytes on stdin. may be one or more concatenated frames.

**output**

a single-line JSON array followed by a newline. each element has `command`, `headers`, and `body_b64` (standard Base64). on error: `{"error":"<reason>"}` and exit 1. empty stdin returns `[]` and exits 0.

**spec summary**

frame structure: `COMMAND\n (key:value\n)* \n body\x00`

header values must be processed for escape sequences: `\r`, `\n`, `\c`, `\\`. duplicate header keys must be resolved per spec. body length is determined by `content-length` if present, otherwise by the first NULL byte.

all rules for escape processing, duplicate key resolution, content-length parsing, and error conditions are defined in `/app/stomp_spec.md`.

**how to run**

```
ruby /app/parser.rb < input_frames
```

pure Ruby stdlib, no gems, no network.
