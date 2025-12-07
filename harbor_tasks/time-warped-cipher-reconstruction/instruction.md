You need to build a Python command-line tool "/app/trace_reconstruct.py" that can decrypt data captured from several “time-warped” encryption sessions. The captured data is messy: timestamps are wrong, jitter hints are
misleading, headers may be corrupted, and keystream information is only partially available. Your tool must rebuild a coherent global timeline across all sessions, infer the shared keystream, detect contradictions,
and recover plaintext wherever possible. It must also produce a detailed forensic report and behave deterministically under all conditions.

You must implement a Python CLI tool in exactly one file:

      /app/trace_reconstruct.py

Use only the PyYAML library for YAML parsing (safe loader) and the Python
standard library otherwise. When checking file readability, rely on filesystem
read bits (e.g., `os.stat(path).st_mode & 0o444`) rather than elevated
permissions.

---

1. CLI REQUIREMENTS

---

The tool exposes exactly one subcommand: `reconstruct`.

Usage (flags must appear in THIS exact order):

      python trace_reconstruct.py reconstruct \
        --policy POLICY_FILE \
        --capture CAPTURE_FILE \
        --plaintext OUTPUT_PLAINTEXT_FILE \
        --report OUTPUT_REPORT_FILE \
        [--strict]

Rules:
• Only the `reconstruct` subcommand is accepted; anything else exits with code 2.
• Flags must appear exactly in the order shown above, with no extra positional
arguments. Omitted, unknown, or duplicate flags must exit with code 2.
• The optional `--strict` flag takes no argument and must appear only at the end;
otherwise exit code 2.
• Any invocation not matching the exact allowed flag structure must exit with status code 2.
• Resolve all relative paths as if the working directory is `/app`. Create parent
directories for outputs if needed.

---

2. POLICY FILE (YAML)

---

The policy YAML describes how to interpret timestamps, jitter, drift,
modes, and keystream behavior. It uses only simple key/value YAML (no advanced
structures) and must be parsed with the PyYAML library using a safe loader
(`yaml.safe_load`). Do not hand-roll a parser or rely on ad-hoc string parsing.

Required fields (strict mode):
• version (string or number)
• time_model.base_clock_hz
• time_model.max_backwards_jump_ms
• jitter.hard_cap_ms
• keystream.max_gap_bytes
• modes: list of objects with fields name and header_template_hex

Non-strict mode may apply deterministic defaults when some of these are absent,
but **strict mode must exit 3 if any of the above mentioned fields are missing**.

Requirements:
• PyYAML (safe loader) **must** be used; importing a stubbed `yaml.safe_load`
should still be honored.
• If the file is unreadable (no filesystem read bits), exit with status code 4.
• Malformed or invalid YAML must exit with status code 3.
• If the loaded YAML is not a mapping, exit with status code 3.
• If none of the recognized top-level keys (version/time_model/jitter/keystream/modes)
exist, exit with status code 3.
• Strict mode: missing required fields exits with status code 3 and logs a policy
anomaly. If a keystream section or modes key exists, `modes` must be a non-empty
list; otherwise exit code 3.
• Every entry in `modes` must be an object containing both `name` and
`header_template_hex`. Strict mode must exit with status code 3 if any entry is
missing either field, even if unused. Non-dictionary mode entries also force
exit code 3 in strict mode.
• Deterministic defaults (non-strict): base_clock_hz defaults to 1000 (or resets to
1000 if non-positive); jitter.hard_cap_ms defaults to 50; max_backwards_jump_ms
defaults to 0; keystream.max_gap_bytes defaults to 0.

---

3. CAPTURE FILE (JSON)

---

The capture file defines sessions, their modes, and their ciphertext blocks.

Requirements:
• If capture file is unreadable then you must exit with status code 4.
• If JSON is invalid then exit with status code 3.
• sessions must be a list.
• session_id values must be unique.
• Each block must include:

- local_timestamp
- jitter_hint_ms
- header_hex
- cipher_hex
- block_index

• Invalid hex or missing required fields:

- If strict mode, then exit with status code 3
- If non-strict mode, then skip block and log anomaly
  • Unreadable capture file (failed read bits or open) must exit with status code 4,
  not 3.
  • Strict mode: capture missing `sessions` or with non-list sessions must exit with
  code 3. Non-strict mode logs a warning anomaly and treats sessions as empty.
  • Duplicate session_id values must cause exit code 3 in strict mode; non-strict
  continues but records a warning anomaly.
  • Blocks must be dictionaries. Non-dict blocks exit with code 3 in strict mode or
  are skipped with a warning anomaly in non-strict mode.
  • Block ordering: process sessions sorted by session_id (stringified), and blocks
  sorted by block_index for determinism.
  • Non-strict skips malformed blocks or bad hex but must record a warning anomaly
  describing the skip.

---

4.  GLOBAL TIMELINE RECONSTRUCTION

You must convert each block’s local timestamp into a corrected global timestamp using
the policy’s time model and jitter parameters. All timestamp math must be performed
using integer arithmetic only; floating-point operations are not allowed anywhere in
the pipeline.

For each block, you must apply:

- the base clock rate from the policy (time_model.base_clock_hz), treated as an
  integer after any normalization,
- the per-session clock offset in milliseconds (clock_offset_ms), taken from the
  capture if present or defaulting to zero,
- a jitter adjustment derived from the block’s jitter hint and jitter.hard_cap_ms.

  4.1 Integer-only conversion to adjusted timestamp:

- Interpret local_timestamp as an integer tick count from the capture.
- Derive an integer-only scale factor that converts ticks into milliseconds. This
  factor must correspond to “1000 milliseconds per second divided by
  time_model.base_clock_hz”, but implemented using only integer multiplication
  and integer division (no floats).
- Use that integer scale factor to convert local_timestamp into milliseconds by
  multiplying first and then dividing, always using integer operations.

- Derive the jitter adjustment by taking the block’s jitter hint in milliseconds
  and clamping it between negative jitter.hard_cap_ms and positive
  jitter.hard_cap_ms, again using only integer math.
- Compute the adjusted timestamp in milliseconds for the block as:
  converted local time in milliseconds plus clock_offset_ms plus the clamped
  jitter adjustment.
- The final adjusted timestamp for each block must be an integer number of
  milliseconds. Any implementation that uses floating-point numbers or different
  rounding behavior is forbidden.

  4.2 Backwards-jump constraints (per session):

For each session considered on its own:

- Sort blocks by block_index (and apply any additional per-session ordering you
  already define elsewhere in this task).
- Walk the blocks in that order and compare each block’s adjusted timestamp with
  the previous block in the same session.
- If the current block’s adjusted timestamp is greater than or equal to the
  previous one, it is always allowed.
- If the current block’s adjusted timestamp is less than the previous one,
  compute how many milliseconds it goes backwards by subtracting the current
  adjusted timestamp from the previous adjusted timestamp.

  - If this backwards movement is less than or equal to
    time_model.max_backwards_jump_ms, it is allowed.
  - Otherwise:

    - In strict mode, you must treat this as a fatal error and exit with status
      code 3.
    - In non-strict mode, you must continue processing but record a
      timeline_backwards_jump anomaly that identifies the session and the
      affected block indices and includes the observed negative difference in
      milliseconds.

      4.3 Backwards-jump constraints (global merged timeline):

You must also enforce the same backwards-jump rule on the globally merged timeline
of all blocks across all sessions:

- Construct a single global sequence of all blocks using the deterministic
  ordering rules described in section 4.4.
- Walk this global sequence in order and compare each block’s adjusted timestamp
  with the previous block in the global sequence.
- If the current block’s adjusted timestamp is less than the previous one,
  compute the backwards movement in milliseconds as the difference between the
  previous adjusted timestamp and the current adjusted timestamp.
  - If this backwards movement is greater than time_model.max_backwards_jump_ms,
    then:
    - In strict mode, you must exit with status code 3.
    - In non-strict mode, you must continue but record a
      timeline_backwards_jump anomaly that explicitly notes that the violation
      occurred in the global timeline.

You must never silently ignore a backwards jump that exceeds the configured
tolerance in either per-session or global views.

4.4 Deterministic tie-breaking and ordering

Whenever you need to produce a single, total order over blocks from possibly
different sessions (for example, for keystream inference, for any global
“timeline” structure in the forensic report, or for any cross-session analysis),
you must order blocks using the following key, in this exact priority order:

- adjusted timestamp in milliseconds, ascending
- session identifier, compared as a string, ascending
- block index within the session, ascending
- original local timestamp from the capture, ascending

This ordering must be applied consistently wherever a global sequence of blocks is
required.

Per-session views in the plaintext output (for example, the blocks list inside
each session object) may remain primarily sorted by block_index as previously
defined, but any place where blocks from multiple sessions are merged into a
single ordered list must use the four-component ordering above.

4.5 Strict vs non-strict behavior summary

- In strict mode:
  - Any backwards jump that exceeds time_model.max_backwards_jump_ms in either
    the per-session sequence or the global merged timeline must cause exit code 3.
- In non-strict mode:
  - You must never ignore such violations.
  - You must record timeline_backwards_jump anomalies that indicate whether the
    violation was detected in a per-session view or in the global merged
    timeline, and then continue deterministically.

---

5. KEYSTREAM INFERENCE

---

All sessions use slices of one global stream-cipher keystream.

Requirements:
• Infer keystream bytes using policy-defined header templates.
• Use overlaps across sessions/blocks to propagate constraints.
• Handle unknown keystream gaps using policy.keystream.max_gap_bytes.
• When header_template_hex is known, the corresponding plaintext bytes for the
header must appear in output plaintext.
• Detect contradictions in inferred keystream values:

- If strict mode then exit with status code 3
- If non-strict mode, then resolve deterministically and log anomaly
  • Contradictions are detected by matching `(local_timestamp, header_hex)` pairs
  that produce different cipher_hex strings. Non-strict mode keeps the first value
  deterministically.
  • Enforce `max_gap_bytes` by comparing cipher length to header template length;
  gaps above the limit produce exit code 3 in strict mode or a warning anomaly
  otherwise.

---

6. DECRYPTION

---

After timestamps and keystream offsets are inferred:

    • Decrypt bytes where keystream is known.
    • Mark unknown plaintext bytes deterministically (e.g., "??" or index list).
    • Do not stop on partial decryption failures.
    • Decryption must be deterministic.

---

7. OUTPUT FILES

---

The tool must produce two JSON files:

(A) Plaintext Output JSON:
• MUST be valid JSON with top-level keys exactly: capture_id, status, sessions.
• status MUST be one of "OK", "PARTIAL", or "FAILED"; it MUST be "FAILED" whenever
the process exit code is non-zero, otherwise "OK"/"PARTIAL" based on keystream completeness.
• sessions MUST be a list sorted by session_id (stringified); each session object MUST include:

- session_id
- mode
- blocks: list sorted by block_index where each block object MUST include: - block_index - adjusted_timestamp_ms - keystream_start (may be constant 0) - cipher_hex - plaintext_hex (or plaintext) using header_template_hex when available,
  otherwise header_hex; unknown bytes MUST be deterministically marked (e.g., "??")
  and a plaintext_gaps list MUST describe gaps. - anomalies: list of anomalies for that block (may be empty)
  • These field names are requirements, not examples; the structure above is mandatory.

(B) Forensic Report JSON:
• MUST be valid JSON with top-level keys exactly: capture_id, policy_version,
mode_summary, timeline, keystream, anomalies, strict_mode, exit_code.
• strict_mode MUST reflect whether the --strict flag was provided (boolean).
• exit_code MUST equal the actual process exit code (integer) from the run.
• anomalies MUST be a list sorted deterministically by session_id (stringified),
block_index (None first), type, and message.
• This file MUST ALWAYS be written, even on failure; the required keys above are
mandatory schema, not illustrative.

---

8. DETERMINISM REQUIREMENTS

---

    • Same inputs must always produce identical outputs.
    • Sort sessions, blocks, and anomalies in deterministic order.

• No randomness allowed.
• All file resolution must assume working directory = /app.
• Running the tool twice with the same inputs must produce identical plaintext
and report files byte-for-byte.

---

9. EXIT CODES

---

    • 0 -> success
    • 2 -> CLI usage error
    • 3 -> semantic/structural error or strict-mode contradiction
    • 4 -> unreadable policy or capture file

    A forensic report must still be written for all non-zero exit codes.
    If a policy file is unreadable then you must exit with status code 4, not 0.
    If capture file is unreadable, then you must exit with status code 4, not 3.
    If a policy file has malformed yaml, then you must exit with status code 3.
