### INTRODUCTION
This task requires you to implement a fully deterministic Python command-line tool that analyzes multiple synthetic authentication log files to detect forged login attempts. The logs are noisy, partially
redacted, and inconsistent. Your tool must reconstruct user behavior patterns, evaluate the structural integrity of authentication tokens, infer missing data where possible, and classify each trace as legitimate or forged.

In addition to basic normalization, this “hard mode” specification introduces cross-trace inference, global uniqueness constraints, and behavioral rules that depend on the order and relationships between traces. Outputs must be byte-identical for identical inputs. No randomness is allowed.

The working directory is always `/app`.

### TOOL LOCATION & ENTRYPOINT

You must implement a fully deterministic Python CLI tool located at:

    /app/auth_analysis.py

All logic for the task MUST live in exactly this file. Tests will be
run from the working directory:

    /app

The tool must be runnable via the Python interpreter:

    python /app/auth_analysis.py


### CLI SPECIFICATION

The ONLY valid invocation is:

    python /app/auth_analysis.py analyze --policy /app/POLICY.yml --logs /app/LOGS_DIR --output /app/OUT_DIR

Rules (must ALL be enforced):

• Subcommand MUST be exactly `analyze`.
• Flags MUST appear in this exact order:
      1. --policy
      2. --logs
      3. --output
• Any missing flag, extra flag, extra argument, or out-of-order flag:
      → stderr must begin with the ASCII string "USAGE_ERROR"
      → exit code MUST be 2
      → OUT_DIR must NOT be created
• OUT_DIR is created **only on successful completion** (exit 0 or exit 1).

Valid exit codes:

    0 — Success, no forged traces
    1 — Success, forged traces exist
    2 — CLI usage error
    3 — Policy/log/structural error (do not create OUT_DIR)

On successful completion (exit 0 or exit 1):
• stderr MUST be empty (no warnings or progress output).

## Extra CLI Flags Forbidden (STRICT)

The CLI must reject any flag or option beyond:

    analyze --policy <path> --logs <dir> --output <dir>

If any additional flag or argument appears (even if syntactically valid, or something like `--help`):

- stderr MUST start with `USAGE_ERROR`
- exit code MUST be 2
- OUT_DIR MUST NOT be created

### POLICY FILE REQUIREMENTS

The policy file MUST exist at the path provided to `--policy` and MUST contain exactly this structure:

    timing:
      response_min_ms: <number>
      response_max_ms: <number>
      user_rhythm_tolerance_ms: <number>
    entropy:
      min_token_entropy_bits: <number>
    anomalies:
      max_allowed_structural_anomalies: <number>
      max_allowed_behavioral_anomalies: <number>
    clustering:
      max_rhythm_distance: <number>
      max_token_structure_distance: <number>

Validation rules:

• Before reading the file:
      mode = os.stat(path).st_mode
      if (mode & 0o444) == 0:
          → structural error, exit 3

• File must be valid UTF-8 text.
• YAML must decode successfully.
• All fields shown in the schema must be present.
• All scalar fields must be numeric (int or float).
• Any violation → exit 3 (no OUT_DIR should be created).

## Policy Strict Field Matching (STRICT)

The policy file must contain **exactly and only** the required top-level sections:
    timing, entropy, anomalies, clustering

No other top-level sections may appear.

Within each section, the policy must contain exactly the required fields documented in the schema. Extra keys in any section are disallowed and MUST cause exit code 3 (no OUT_DIR created).

### LOG DIRECTORY & LOG FILE REQUIREMENTS

• `--logs` must point to an existing directory.
• Only process files with `.json` suffix (deterministically sorted by filename, e.g. using lexicographic order).
• Ignore all non-JSON files.
• Each JSON file must:
    – Have POSIX read permission (0o444 check).
    – Decode as strict UTF-8.
    – Decode as a JSON array.
• Any unreadable file, decode failure, or malformed JSON → exit 3 (no OUT_DIR should be created).

----------------------------------------------------------------------
PROCESSING PIPELINE (DETERMINISTIC)
----------------------------------------------------------------------
The processing pipeline MUST be deterministic and MUST run in this conceptual order:

## Step 1: Load & validate policy

• Load the policy file from `--policy`.
• Apply all policy validation rules (including strict structure and numeric checks).
• On any failure → exit 3 (no OUT_DIR created).

## Step 2: Load all JSON traces (deterministic ordering)

• Enumerate all `.json` files in `--logs` in lexicographic order.
• For each file, parse it as a JSON array.
• For each array element (trace object), in array order, append it to a global sequence of raw traces.
• The **global load order** is defined as:
    – First by sorted file name.
    – Then by index position within each file’s array.

All normalization, anomaly detection, clustering, and output MUST be based on this global load order.

## Step 3: Normalize & repair each trace

For every trace in global load order, create:
    normalized_fields: {}   # final deterministic values
    inferred_fields: {}     # only the fields that were repaired/inferred
    structural_anomalies: {count: 0, details: []}
    behavioral_anomalies: {count: 0, details: []}

**Required normalization rules:**

### trace_id

• If `trace_id` is present in the raw trace:
    – Use it as the initial candidate (before uniqueness rules).
• If `trace_id` is missing:
    – Assign deterministic `"trace_<N>"` with `N = 1,2,3,…` in **global load order** (1-based).
    – Record this assignment in `inferred_fields["trace_id"]`.

(Global uniqueness and collision handling is specified later under “Extended Normalization & Inference Rules”.)

### device_id

• If `device_id` is present and non-empty:
    – Normalize it to lowercase (e.g., `"DEVICE-01"` → `"device-01"`).
• If `device_id` is missing or an empty string:
    – Set:
          device_id = "unknown_device_<trace_id>"

      where `<trace_id>` is the (possibly inferred) trace_id for this trace at this stage.

    – Record this inference in `inferred_fields["device_id"]`.
    – This is a **structural anomaly**:
        * increment `structural_anomalies.count` by 1
        * append a non-empty string to `structural_anomalies.details` (must describe missing device_id)

### timestamp_ms  (MANDATORY STRUCTURAL RULE)

A timestamp is a **structural anomaly** if it is:
• missing, or
• null, or
• not an integer, or
• an integer < 0.

When such an anomaly occurs for a trace:
• `structural_anomalies.count += 1`
• `structural_anomalies.details` must include a non-empty message
  describing the issue.
• `timestamp_ms` MUST be set to deterministic placeholder `0`.
• All repairs must appear in `inferred_fields` (e.g. record that
  `timestamp_ms` was set to 0).
• **NO behavioral anomaly rules run for such traces** (behavioral
  checks are completely skipped for any trace that has **any**
  structural anomalies, regardless of which field caused them).

### user_hint, challenge, response, auth_token
• If missing or null:
    – Fill with deterministic placeholder values such as:
        * `user_hint`     → `"unknown_user"`
        * `challenge`     → `"unknown_challenge"`
        * `response`      → `"unknown_response"`
        * `auth_token`    → `"unknown_auth_token"`
    – Record each such repair in `inferred_fields`.

• For `challenge`, `response`, and `auth_token`, missing/null/empty values are treated as **structural anomalies** (structural repairs):
    – increment `structural_anomalies.count` by 1 per repaired field
    – append a non-empty details string describing the repair
    – as a result, behavioral checks (including token v2 checks) are skipped for that trace

• If `user_hint` is present as a string:
    – Normalize it by:
        1) stripping leading/trailing whitespace
        2) applying Unicode NFKC normalization
        3) converting to lowercase
    – If the normalized value differs from the original (non-null) value, record the normalized value in `inferred_fields["user_hint"]`.
    – If the normalized value is empty after stripping whitespace, treat `user_hint` as missing (Extended rule A applies).

NOTE: Extended rules below refine `user_hint` inference semantics.

### metadata

• `metadata` is not required for tests; it may be ignored or normalized
  minimally (e.g., ensure it is a dict, or store it as-is).

### Field inclusion guarantee

The following fields MUST appear in `normalized_fields` for every trace:

    trace_id, user_hint, device_id, challenge, response,
    auth_token, timestamp_ms

Any field appearing in `inferred_fields` MUST also appear in
`normalized_fields`.

### EXTENDED NORMALIZATION & INFERENCE RULES (HARD MODE)

The following rules are in addition to the basic normalization rules above and MUST be implemented as part of Step 3. They introduce cross-trace dependencies and stricter invariants.

All extended rules must operate in a deterministic manner based on the global load order defined in Step 2.

## A. Cross-trace user_hint inference by device_id

1. Normalize `trace_id`, `device_id`, and `timestamp_ms` for the trace as described above.
2. A `user_hint` is considered **missing** if:
      • it is absent, or
      • it is null, or
      • it is a string that is empty or only whitespace.
3. Define placeholder user_hints as:
      • exactly `"unknown_user"`, or
      • any string that starts with `"unknown_user_"`.
4. Maintain a deterministic mapping during processing:
        last_non_placeholder_user_hint_by_device[device_id] -> user_hint

    where the user_hint stored is not a placeholder as defined above.
5. For each trace with missing `user_hint`:
      • If there exists an earlier trace (in global load order) with the same normalized `device_id` and a non-placeholder `user_hint`,
        then:
          – Reuse the most recent such `user_hint` for this trace.
      • Otherwise:
          – Set:
                user_hint = "unknown_user_<device_id>"

            where `<device_id>` is the normalized device_id value.
6. Any user_hint value produced by this rule MUST be recorded in `inferred_fields["user_hint"]`.
7. The final `user_hint` must be written into `normalized_fields["user_hint"]` as usual.

This rule is applied on-the-fly as traces are processed in global load order.

## B. Global uniqueness of normalized trace_id

After applying the base `trace_id` rule (given value or `"trace_<N>"`), you MUST enforce global uniqueness of the **normalized** `trace_id` values across all traces.

1. Maintain a deterministic mapping:
        trace_id_counts[base_trace_id] -> count

2. For each trace, let `candidate_id` be the `trace_id` produced by the base rule:

    • If `candidate_id` has not been seen before:
        – Use it as-is.
        – Record `trace_id_counts[candidate_id] = 1`.
    • If `candidate_id` has been seen before:
        – Increment `trace_id_counts[candidate_id]` to `k` (starting from 2 on the first duplicate).
        – Replace the trace’s `trace_id` with:
              f"{candidate_id}__dup_{k}"

3. If the input trace already had a `trace_id` and it gets renamed due to a collision, this rename MUST be recorded in `inferred_fields["trace_id"]`.
   The value of `inferred_fields["trace_id"]` MUST be exactly the final unique `trace_id` string assigned to that trace (e.g., `"dup__dup_2"`).
4. All per-trace files MUST use the **final** unique `trace_id` in both their content and filename, as required by the Per-Trace File Naming rules.

## C. Per-user timestamp monotonicity (behavioral rule)

This rule defines a **behavioral anomaly** based on timestamp ordering per user. It MUST respect the constraint that behavioral checks are skipped whenever structural anomalies exist.

1. This rule applies **only** to traces that have:
      • `structural_anomalies.count == 0`, and
      • a valid `timestamp_ms` (integer ≥ 0 as produced by normalization).
2. Consider clusters keyed by normalized `user_hint`. Maintain:
        last_timestamp_by_user[user_hint] -> timestamp_ms

3. For each such trace in global load order:
      • Let `prev_ts = last_timestamp_by_user.get(user_hint)`.
      • If `prev_ts` is not `None` and `timestamp_ms < prev_ts`:
          – Treat this as a **behavioral anomaly**.
          – Increment `behavioral_anomalies.count` by 1.
          – Append a non-empty string to `behavioral_anomalies.details` that MUST contain the substring `"out_of_order_timestamp"`.
      • Update `last_timestamp_by_user[user_hint]` to the current `timestamp_ms`.

This rule MUST NOT run for traces that already have structural anomalies.

## D. Challenge/response/token length–based behavioral anomalies

The following rules apply only when `structural_anomalies.count == 0` for a trace. They may fire regardless of whether the values were inferred, as long as the trace is structurally sound.

# Challenge/response length mismatch

1. Let:

        Lc = len(normalized_fields["challenge"])
        Lr = len(normalized_fields["response"])

2. Define a deterministic threshold derived from the policy:

        max_length_diff = int(policy["clustering"]["max_rhythm_distance"])

    (You may cast to int if the policy value is float.)
3. If:

        abs(Lc - Lr) > max_length_diff

    then:

    • Increment `behavioral_anomalies.count` by 1.
    • Append a non-empty string to `behavioral_anomalies.details` that MUST contain the substring `"length_mismatch"`.
      (For example: `"challenge_response_length_mismatch"`.)

# Auth token minimum length from entropy bits

1. Let:

        token     = normalized_fields["auth_token"]
        token_len = len(token)
        min_bits  = policy["entropy"]["min_token_entropy_bits"]

2. Derive a deterministic minimum length using a hexadecimal-entropy
    intuition:

        min_token_length = (min_bits + 3) // 4

    (This is equivalent to `ceil(min_bits / 4)` using integer arithmetic.)
3. If `token_len < min_token_length`:

    • Increment `behavioral_anomalies.count` by 1.
    • Append a non-empty string to `behavioral_anomalies.details` that MUST contain the substring `"weak_auth_token_length"`.

## E. Auth token v2 integrity & nonce replay (behavioral rules)

This rule set introduces deterministic cryptographic validation and cross-trace replay detection. It is intentionally strict and MUST be implemented.

This rule applies only when `structural_anomalies.count == 0` for a trace.
If `structural_anomalies.count > 0` for any reason (including missing device_id, missing challenge/response/auth_token, or invalid timestamp_ms):
- Do NOT attempt any v2 parsing/verification.
- `fingerprint_comparison["token_v2"]["status"]` MUST be `"skipped_structural"`.

### token_v2 status semantics

For every trace you MUST set `fingerprint_comparison["token_v2"]["status"]` deterministically as follows:

- `"skipped_structural"`: `structural_anomalies.count > 0` (v2 parsing/verification is skipped entirely).
- `"not_v2"`: `structural_anomalies.count == 0` AND the normalized `auth_token` does **not** start with the literal prefix `v2.`.
  - This is **not** an anomaly; do not increment `behavioral_anomalies.count` for being non-v2.
- `"valid"`: `structural_anomalies.count == 0`, the token starts with `v2.`, and it passes **all** v2 checks in this section (format, payload decode/schema, canonical payload bytes, signature, payload-to-trace consistency, and nonce replay check).
  - When status is `"valid"`, the v2 rules in this section MUST NOT increment `behavioral_anomalies.count`.
- `"invalid"`: `structural_anomalies.count == 0`, the token starts with `v2.`, and **any** v2 check in this section fails (including nonce replay).

Additionally, these `token_v2` fields MUST follow this evaluation order and nullability:

1. If status is `"skipped_structural"` or `"not_v2"`: set `nonce`, `sig_valid`, `payload_canonical`, and `payload_matches` to `null`.
2. If the token starts with `v2.` and fails format/Base64URL decoding (`"invalid_token_format"`): set all four fields to `null`.
3. If payload UTF-8/JSON/schema validation fails (`"invalid_token_payload"`): set all four fields to `null` (including `nonce`).
4. After a payload object is decoded successfully:
   - Set `nonce` to the decoded payload nonce string `payload["n"]` (it is guaranteed to match `^[0-9a-f]{16}$` by the schema rules); otherwise `null`.
   - Compute `payload_canonical` by comparing the embedded payload bytes to the canonical serialization defined below.
   - Compute `sig_valid` by verifying the signature over the canonical payload bytes (even if `payload_canonical` is `false`).
   - Compute `payload_matches` by checking the payload fields match the trace fields exactly (rules below).

### v2 token format (STRICT)

If `normalized_fields["auth_token"]` begins with the literal prefix `v2.` then it MUST conform to:

    v2.<payload_b64url>.<sig_b64url>

where:
- `<payload_b64url>` and `<sig_b64url>` are Base64URL-encoded (RFC 4648 URL-safe alphabet) strings with **no** `=` padding characters.
- Base64URL components MUST be non-empty and MUST match this exact regex:

      ^[A-Za-z0-9_-]+$

  (So characters like `+`, `/`, whitespace, or `=` are invalid.)
- The token MUST contain exactly two `.` separators (3 total components).

If the token starts with `v2.` but violates any of the format rules above:
- Increment `behavioral_anomalies.count` by 1.
- Append a `behavioral_anomalies.details` message containing the substring `"invalid_token_format"`.

NOTE (STRICT): Any Base64URL decoding failure (invalid alphabet, invalid padding, etc.) MUST be treated as `"invalid_token_format"` (not `"invalid_token_payload"`). Only tokens that pass the format + Base64URL decoding checks proceed to payload decoding/schema validation.

### v2 payload decoding & schema (STRICT)

For v2 tokens, decode `payload_b64url` as strict UTF-8 JSON bytes. The decoded JSON MUST be an object with **exactly** the following keys (no extras):

    {
      "u": <string>,   # user_hint
      "d": <string>,   # device_id (normalized lowercase)
      "ts": <int>,     # timestamp_ms
      "c": <string>,   # challenge
      "r": <string>,   # response
      "n": <string>    # nonce, exactly 16 lowercase hex characters
    }

`n` MUST match the regex: `^[0-9a-f]{16}$`.

If the payload cannot be decoded as UTF-8, cannot be parsed as JSON, is not an object, has missing/extra keys, has wrong types, or has an invalid nonce format:
- Increment `behavioral_anomalies.count` by 1.
- Append a details message containing the substring `"invalid_token_payload"`.

### Canonical payload requirement (STRICT)

The payload JSON bytes embedded in the token MUST be canonical. Define canonical serialization as:

    json.dumps(payload_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

If the decoded payload bytes are not exactly equal to this canonical form:
- Increment `behavioral_anomalies.count` by 1.
- Append a details message containing the substring `"non_canonical_token_payload"`.

### v2 signature verification (STRICT)

For v2 tokens, compute the signature as HMAC-SHA256 over the canonical payload bytes using a deterministic per-policy key:

    key_material = f"{int(policy['entropy']['min_token_entropy_bits'])}|{int(policy['timing']['response_min_ms'])}|{normalized_fields['device_id']}"
    key_bytes = sha256(key_material.encode("utf-8")).digest()
    expected_sig = hmac.new(key_bytes, canonical_payload_bytes, sha256).digest()

`sig_b64url` MUST equal `expected_sig` encoded as Base64URL with no padding.

If the signature does not verify:
- Increment `behavioral_anomalies.count` by 1.
- Append a details message containing the substring `"invalid_token_signature"`.

### v2 payload-to-trace consistency (STRICT)

For v2 tokens, the payload MUST be self-consistent with the normalized trace fields:

    payload["u"]  == normalized_fields["user_hint"]
    payload["d"]  == normalized_fields["device_id"]
    payload["ts"] == normalized_fields["timestamp_ms"]
    payload["c"]  == normalized_fields["challenge"]
    payload["r"]  == normalized_fields["response"]

If any mismatch occurs:
- Increment `behavioral_anomalies.count` by 1.
- Append a details message containing the substring `"token_payload_mismatch"`.

### Cross-trace nonce replay detection (STRICT)

Maintain a deterministic set:

    seen_nonces_by_device[device_id] -> set(nonce_strings)

For each structurally sound trace whose token is a v2 token with a successfully decoded payload nonce:
- If `nonce` has already been seen for this `device_id` in any earlier trace (global load order), increment `behavioral_anomalies.count` and append a details message containing `"replayed_nonce"`.
- Otherwise, record the nonce as seen for that device.

These extended behavioral rules (C, D, and E) integrate into the existing anomaly and
classification system. Structural anomalies still take priority over
behavioral anomalies when computing legitimacy.

## F. Per-device commit hash chain (behavioral rules)

This rule introduces a deterministic per-device hash chain that agents must compute correctly across traces and optionally verify against `metadata.commit`.

This rule applies only when `structural_anomalies.count == 0` for a trace.

### Canonical chain payload (STRICT)

Define a canonical object for every trace (after all normalization and inference rules, including global trace_id uniqueness and user_hint inference):

    chain_payload = {
      "auth_token": normalized_fields["auth_token"],
      "challenge": normalized_fields["challenge"],
      "device_id": normalized_fields["device_id"],
      "response": normalized_fields["response"],
      "timestamp_ms": normalized_fields["timestamp_ms"],
      "trace_id": normalized_fields["trace_id"],
      "user_hint": normalized_fields["user_hint"]
    }

Define canonical bytes as:

    chain_payload_bytes = json.dumps(chain_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

### Chain hash update (STRICT)

Maintain deterministic per-device state:

    prev_chain_hash_by_device[device_id] -> bytes

Initialization:
    prev_chain_hash_by_device[device_id] = b""  (empty bytes) when the device is first encountered.

For each structurally-sound trace, compute:

    input_bytes = prev_chain_hash_by_device[device_id] + b"\\n" + chain_payload_bytes
    chain_hash  = sha256(input_bytes).digest()
    chain_b64   = base64url_no_padding(chain_hash)

Then update:

    prev_chain_hash_by_device[device_id] = chain_hash

### Commit verification (STRICT)

If the raw trace contains `metadata` as an object and it contains a key `commit`:
  - `metadata["commit"]` MUST be a string
  - It MUST be exactly equal to `chain_b64`

If a commit is present but invalid, increment `behavioral_anomalies.count` and append a details string containing `"commit_mismatch"`.

### Required fingerprint output (STRICT)

For every trace, `fingerprint_comparison["chain"]` MUST exist and MUST contain at least:

    {
      "status": "skipped_structural" | "computed",
      "hash_b64url": <string|null>,
      "commit_present": <bool>,
      "commit_matches": <bool|null>
    }

Rules:
- If structural anomalies exist, `status` MUST be `"skipped_structural"` and all other fields MUST be null/false as appropriate.
- Otherwise, `status` MUST be `"computed"`, `hash_b64url` MUST be `chain_b64`, and the commit booleans must reflect whether a commit existed and matched.

### Required global output file (STRICT)

Write `/app/OUT_DIR/chain_report.json` containing:

    {
      "devices": [
        {
          "device_id": "<string>",
          "total_traces": <int>,
          "mismatched_commits": <int>,
          "final_chain_hash_b64url": "<string>"
        }
      ]
    }

Requirements:
- `devices` MUST be sorted lexicographically by `device_id`.
- `final_chain_hash_b64url` MUST be the last chain hash for that device after processing all traces.

## G. Device-to-user binding (behavioral rule)

This rule detects forged behavior when a single device appears to authenticate as multiple distinct non-placeholder users.

This rule applies only when `structural_anomalies.count == 0` for a trace.

Maintain deterministic mapping:

    first_non_placeholder_user_by_device[device_id] -> user_hint

Rules:
1. Placeholder user_hints are exactly `"unknown_user"` or any string starting with `"unknown_user_"`.
2. For each trace:
   - If `normalized_fields["user_hint"]` is a placeholder, do nothing for this rule.
   - Otherwise, if this is the first non-placeholder user for `device_id`, record it.
   - Otherwise, if it differs from the recorded value, increment `behavioral_anomalies.count` and append a details string containing `"device_user_collision"`.

## H. Per-user response rhythm profile (behavioral rules)

This rule introduces a two-phase, deterministic "rhythm" analysis based on the time deltas between consecutive traces for the same user in global load order.

This rule applies only when `structural_anomalies.count == 0` for a trace.

### Phase 1: delta collection (STRICT)

Maintain:

    last_timestamp_by_user[user_hint] -> timestamp_ms
    deltas_by_user[user_hint] -> [delta_ms...]

For each structurally-sound trace in global load order:
- Let `prev_ts = last_timestamp_by_user.get(user_hint)`.
- If `prev_ts` is `None`, there is no delta for this trace (it is the first trace for that user).
- Otherwise compute:

      delta_ms = timestamp_ms - prev_ts

  If `delta_ms < 0`, do NOT add it to `deltas_by_user` (it is already handled by the out-of-order timestamp anomaly rule).
  If `delta_ms >= 0`, append it to `deltas_by_user[user_hint]`.

Update `last_timestamp_by_user[user_hint] = timestamp_ms` for every structurally-sound trace regardless of whether `delta_ms` was negative.

### Phase 2: median + anomaly checks (STRICT)

For each user_hint with at least one collected delta, compute a deterministic median:

- Sort that user's deltas ascending.
- Let `n = len(deltas)`.
- Define:

      median_delta_ms = deltas[(n - 1) // 2]

  (This is the "lower median" for even `n`, and avoids floats.)

For each trace with a non-negative `delta_ms`:

1) Range check (always applies):
- If `delta_ms < policy["timing"]["response_min_ms"]` OR `delta_ms > policy["timing"]["response_max_ms"]`:
  - Increment `behavioral_anomalies.count` by 1.
  - Append a details string containing `"response_time_out_of_range"`.

2) Outlier check (applies only when there is sufficient history):
- Only run this check if the user has collected at least 3 deltas total (`len(deltas_by_user[user_hint]) >= 3`).
- If `abs(delta_ms - median_delta_ms) > policy["timing"]["user_rhythm_tolerance_ms"]`:
  - Increment `behavioral_anomalies.count` by 1.
  - Append a details string containing `"rhythm_outlier"`.

### Required fingerprint output (STRICT)

For every trace, `fingerprint_comparison["rhythm"]` MUST exist and MUST contain at least:

    {
      "status": "skipped_structural" | "no_prev" | "computed",
      "delta_ms": <int|null>,
      "in_range": <bool|null>,
      "outlier": <bool|null>
    }

Rules:
- If structural anomalies exist: `"skipped_structural"`, `delta_ms=null`, `in_range=null`, `outlier=null`.
- If this is the first structurally-sound trace for that user: `"no_prev"` and all other fields are null.
- Otherwise: `"computed"`, `delta_ms` is the computed non-negative delta, `in_range` reflects the range check result, and `outlier` is `true/false` (it MUST be `false` if the user has fewer than 3 deltas total).

### Required global output file (STRICT)

Write `/app/OUT_DIR/rhythm_report.json` containing:

    {
      "users": [
        {
          "user_hint": "<string>",
          "total_deltas": <int>,
          "median_delta_ms": <int>
        }
      ]
    }

Requirements:
- `users` MUST be sorted lexicographically by `user_hint`.
- `median_delta_ms` MUST be the deterministic median defined above for each user in the report.

### ANOMALY SYSTEM

    structural_anomalies = {count: int, details: [non-empty strings]}
    behavioral_anomalies = {count: int, details: [non-empty strings]}

• Structural anomalies come only from normalization rules (e.g., timestamp_ms structural checks and any other structural repairs).
• Behavioral anomalies MUST at minimum include those defined in:
    – C (per-user timestamp monotonicity), and
    – D (challenge/response/token length rules), and
    – E (token v2 integrity and nonce replay rules), and
    – F (per-device commit hash chain rules), and
    – G (device-to-user binding rule), and
    – H (per-user response rhythm profile rules).
  You MAY add additional behavioral rules, but tests will rely on the extended rules above being implemented.
• Structural anomalies and behavioral anomalies MUST be recorded separately and used in the forgery classification rules below.

### FORGERY CLASSIFICATION (STRICT)

After all anomalies for a trace have been determined, classification MUST follow these exact rules:

1. If `structural_anomalies.count == 0` AND `behavioral_anomalies.count == 0`:
        → `legitimacy = "legitimate"`

2. If `structural_anomalies.count > 0`:
        if `structural_anomalies.count > policy.anomalies.max_allowed_structural_anomalies`:
            → `legitimacy = "forged"`
        else:
            → `legitimacy = "legitimate"`

3. If `structural_anomalies.count == 0` AND `behavioral_anomalies.count > 0`:
        if `behavioral_anomalies.count > policy.anomalies.max_allowed_behavioral_anomalies`:
            → `legitimacy = "forged"`
        else:
            → `legitimacy = "legitimate"`

4. Structural anomalies ALWAYS take priority over behavioral anomalies. That is, rule (2) MUST be evaluated before rule (3).

### EXIT CODE RULES (STRICT)

After classifying all traces:

    forged_trace_count = number of traces with legitimacy == "forged"

    if forged_trace_count == 0:
        exit code = 0
    else:
        exit code = 1

OUT_DIR must exist only when exit code is 0 or 1. For exit codes 2 or 3 the OUT_DIR directory MUST NOT exist.

### CLUSTERING REQUIREMENTS (STRICT & DETERMINISTIC)

Tests rely on explicit clustering behavior. The clustering algorithm MUST be:

1. **Primary key = normalized user_hint**
    • Missing user_hint values are handled by the normalization and extended inference rules; after normalization, every trace has a user_hint.
2. All traces with the same normalized user_hint MUST belong to the same cluster.
3. Cluster ordering:
    • Compute the set of distinct normalized user_hint values.
    • Sort this set lexicographically (string order).
4. Cluster IDs:
    • Assign:
          group_0001, group_0002, group_0003, ...

      in sorted order of user_hint, using zero-padded 4-digit indices.
5. Every trace MUST reference exactly one valid `cluster_id` that matches the cluster determined by its normalized `user_hint`.

### TRUST MAP REQUIREMENTS

Write `/app/OUT_DIR/trust_map.json` containing:

    {
      "clusters": [
        {
          "cluster_id": "group_000X",
          "trust_score": <0-100>,
          "anomaly_ratios": {
            "structural": <float>,
            "behavioral": <float>
          }
        }
      ],
      "summary": {
        "total_clusters": <int>,
        "total_traces": <int>,
        "forged_traces": <int>
      }
    }

REQUIRED trust_score computation:

Definitions:

- `total_traces_in_cluster` is the number of traces whose `cluster_id` equals this cluster.
- `total_structural_anomalies_in_cluster` is the **sum** of `structural_anomalies.count` across all traces in the cluster.
- `total_behavioral_anomalies_in_cluster` is the **sum** of `behavioral_anomalies.count` across all traces in the cluster.

Worked example:

- If a cluster has 2 traces with `structural_anomalies.count` values `[1, 0]` and `behavioral_anomalies.count` values `[0, 0]`, then:
  - `total_structural_anomalies_in_cluster = 1`, so `structural_ratio = 1/2 = 0.5`
  - `total_behavioral_anomalies_in_cluster = 0`, so `behavioral_ratio = 0/2 = 0.0`
  - `trust_score = max(0, 100 - round(0.5*50) - round(0.0*50)) = 75`

    structural_ratio = total_structural_anomalies_in_cluster / total_traces_in_cluster
    behavioral_ratio = total_behavioral_anomalies_in_cluster / total_traces_in_cluster

    trust_score = max(
                      0,
                      100
                      - round(structural_ratio * 50)
                      - round(behavioral_ratio * 50)
                    )

• `clusters` list MUST be lexicographically sorted by `cluster_id`.
• `summary.total_clusters` MUST equal the number of cluster objects in `clusters`.
• `summary.total_traces` MUST equal the total number of traces across all clusters.
• `summary.forged_traces` MUST equal the total number of traces whose `legitimacy` is `"forged"`.

### INCIDENT REPORT REQUIREMENTS

Write `/app/OUT_DIR/incident_report.json` with:

    {
      "total_traces": <int>,
      "total_legitimate": <int>,
      "total_forged": <int>,
      "suspected_attack_clusters": [...],
      "high_risk_devices": [...],
      "narrative_summary": "<string>"
    }

REQUIRED:
• `total_traces` MUST equal the number of traces processed.
• `total_legitimate` MUST equal the count of traces with `legitimacy == "legitimate"`.
• `total_forged` MUST equal the count of traces with `legitimacy == "forged"`.
• `suspected_attack_clusters` MUST be EXACTLY the set of `cluster_id` values that contain at least one forged trace:
    – No extra cluster_ids.
    – No missing cluster_ids.
    – List MAY be empty if there are no forged traces.
    – The list MUST be sorted lexicographically.
• `high_risk_devices` may be an empty list; tests do not require any specific logic here.
• `narrative_summary` MUST be a non-empty (non-whitespace) string.

### PER-TRACE OUTPUT REQUIREMENTS

For each trace, write:

    /app/OUT_DIR/traces/<trace_id>.json

Each file MUST contain at least:

	    {
	      "cluster_id": "<string>",
	      "legitimacy": "legitimate" | "forged",
	      "structural_anomalies": {...},
	      "behavioral_anomalies": {...},
	      "normalized_fields": {...},
	      "inferred_fields": {...},
	      "fingerprint_comparison": {
	        "token_v2": {
	          "status": "skipped_structural" | "not_v2" | "valid" | "invalid",
	          "nonce": <string|null>,
	          "sig_valid": <bool|null>,
	          "payload_canonical": <bool|null>,
	          "payload_matches": <bool|null>
	        },
	        "chain": {
	          "status": "skipped_structural" | "computed",
	          "hash_b64url": <string|null>,
	          "commit_present": <bool>,
	          "commit_matches": <bool|null>
	        },
	        "rhythm": {
	          "status": "skipped_structural" | "no_prev" | "computed",
	          "delta_ms": <int|null>,
	          "in_range": <bool|null>,
	          "outlier": <bool|null>
	        }
	      }
	    }

    You may store additional fields, but tests will rely on the keys above.

`fingerprint_comparison.token_v2.status` meaning (STRICT):

- `"skipped_structural"`: `structural_anomalies.count > 0`; v2 checks are skipped and all other `token_v2` fields MUST be `null`.
- `"not_v2"`: `structural_anomalies.count == 0` and `auth_token` does not start with `v2.`; all other `token_v2` fields MUST be `null`.
- `"valid"`: the token starts with `v2.` and passes all v2 checks (including nonce replay); no v2 behavioral anomaly is added.
- `"invalid"`: the token starts with `v2.` and fails any v2 check (including nonce replay).

## Per-Trace File Naming (STRICT)

Each trace’s analysis MUST be written to:
    /app/OUT_DIR/traces/<trace_id>.json

where `<trace_id>` is exactly the final normalized trace_id **after** applying global uniqueness and collision rules:
• No extra prefixes.
• No extra numbering (beyond the prescribed `__dup_<k>` rules).
• No zero-padding.
• No additional characters or decorations.

There must be exactly one JSON file per trace, and its name must match the final `normalized_fields["trace_id"]` value.

### JSON SERIALIZATION REQUIREMENTS

All JSON files MUST be written using:
    json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False)

• The result written to disk MUST be byte-for-byte identical across repeated runs on the same input.
• You MUST NOT introduce any non-determinism via key ordering, floating point formatting, or whitespace.

Running the tool twice with different OUT_DIR paths must produce identical file contents (ignoring only the directory prefix in filenames).

### DETERMINISM REQUIREMENTS

• No randomness is allowed (no use of `random`, time-based seeds, UUIDs without fixed seeds, etc.).
• Deterministic ordering of:
    – log files (lexicographic),
    – traces (by file order then array index),
    – clusters (by user_hint then cluster_id),
    – JSON keys (via `sort_keys=True`),
    – and any lists you emit in JSON outputs that are derived from sets (they must be sorted deterministically).
• Placeholder values must be stable across runs.
• Inference rules (including A–D) must produce the same result for identical inputs.
• The implementation MUST NOT depend on OS-specific directory listing order or environmental factors (like locale) for any ordering.
