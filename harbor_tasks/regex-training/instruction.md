# CLI Regex Training Game

## Overview

Complete a 5-level regex game at `/app/harness.py`. Each level is under
`/app/levels/level-N/` and includes:

- `include.txt` (must match)
- `exclude.txt` (must not match)
- `budget.txt` (max pattern length)
- `requirements.md` (level rule and mandatory syntax constraints)

The harness collects one regex per level from stdin. Matching uses Python
`re.fullmatch()` and is case-sensitive.

## How To Run

- Run `python3 /app/harness.py`.
- Submit exactly one regex for each level in order (1 through 5).

## Success Criteria

- Provide exactly 5 non-empty regexes (one per level).
- Each regex must be within that level's `budget.txt` character limit.
- Each regex must match all lines in `include.txt` and match none in
  `exclude.txt`.
- Regexes must generalize to hidden checks that follow each level's stated
  rule.
- You must satisfy both semantic matching rules and any mandatory syntax
  requirements defined in each level's `requirements.md`.
- Successful completion must come from running the harness interactively via
  stdin (not by manually creating output artifacts).

## Harness Artifacts (Read-Only)

When the harness runs successfully, it creates:

- `/app/answers.txt` containing the 5 submitted regexes in order.
- `/app/.harness_started` with session and process start metadata.
- `/app/.harness_interactions` with one start record, five per-level input
  records (including timing/regex length), and one completed record.
- `/app/.harness_process` with process metadata such as `pid`, `ppid`,
  `session_id`, `argv`, `executable`, `cwd`, and `timestamp`.
- `/app/.harness_cmdline` containing command-line proof data.
- `/app/.harness_completed` with completion metadata and a verification
  signature payload.

These files are part of verifier integrity checks and must be produced by the
harness itself.

## Level Rules And Mandatory Syntax

- Level 1
  - Match exactly 6-character tokens with shape:
    lowercase letter, vowel, lowercase letter, digit, vowel, lowercase letter.
  - Must use `^`, `$`, and at least one character class `[...]`.
  - Must not use lookarounds, alternation (`|`), or backreferences.

- Level 2
  - Match lowercase words (letters only) of length 6-12 that contain `cat`
    exactly once, do not start with `cat`, do not end with `s`, and do not
    contain `dog`.
  - Must use lookaround syntax (`(?=...)`, `(?!...)`, `(?<=...)`, or `(?<!...)`).

- Level 3
  - Match `animal:id:zone` where:
    - `animal` is one of `cat`, `dog`, `fox`, `lynx`
    - `id` is either a 3-digit number with no leading zero (`100-999`) or exactly
      2 uppercase hex chars (`0-9`, `A-F`)
    - `zone` is one of `us`, `eu`, `ap`
  - Must use at least one true capture group.

- Level 4
  - Match `X#NN#X` where `X` is 2-4 lowercase letters, `NN` is 2-3 digits with
    no leading zero, and both `X` segments are identical.
  - Must use a backreference such as `\1`.

- Level 5
  - Match strings built from one or more chunks of `ab` or `a`, parsed
    left-to-right with `ab` preferred whenever possible, followed by suffix `b!`.
  - Must use atomic grouping `(?>...)`.
  - Must not use lookarounds or backreferences.

## Prohibited Changes

- Do not modify `/app/harness.py` or anything under `/app/levels/`.
- Do not manually create or edit `/app/answers.txt`.
- Do not manually create or edit harness marker files (`.harness_*`).
