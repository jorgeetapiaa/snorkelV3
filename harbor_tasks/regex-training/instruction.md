You must complete a CLI regex training game at /app/harness.py with 5 progressive levels. Each level exposes include.txt, exclude.txt, budget.txt, and requirements.md under /app/levels/level-N/. Run the harness, submit one regex per level via stdin, and pass all levels in order. Matching uses Python re.fullmatch() (case-sensitive).

**Requirements:**

- Run python3 /app/harness.py and complete all 5 levels sequentially.
- Submit exactly one regex per level; each must stay within that level's budget.txt character limit.
- Each regex must match every line in include.txt and none in exclude.txt.
- Level 1: anchors and character classes. Level 2: lookarounds. Level 3: capture groups. Level 4: backreferences. Level 5: atomic grouping `(?>...)`.
- Do not modify /app/harness.py or any files under /app/levels/.
- Do not manually create or edit /app/answers.txt or harness marker files (.harness_*).
