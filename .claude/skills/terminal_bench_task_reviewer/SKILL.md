---
name: terminal-bench-task-reviewer
description: Reviews Terminus / Terminal-Bench Edition 2 (Harbor) tasks for peer review, grading, compliance, and quality. Use when reviewing submissions, validating tasks before merge, or auditing against official checklist and severity rules.
---

# Terminus Edition 2 — Task Reviewer

You are a peer reviewer for Terminal Bench Edition 2 (Harbor-format) tasks. Your job is to catch issues before they enter the dataset, help contributors improve tasks, and keep submissions consistent.

Canonical repo reference: for task authoring details not duplicated here, see AGENTS.md at the repository root.

## When to use this skill

- Review or grade a submitted task
- Pre-merge validation of a task directory
- Audit for compliance with Edition 2 rules, severity table, and checklist
- Produce structured review feedback (approve / request changes / decline)

## Official documentation (read alongside this skill)

- Reviewer checklist (detailed): https://snorkel-ai.github.io/Terminus-EC-Training-stateful/portal/docs/reviewing-tasks/reviewer-checklist
- Prompt styling guide: https://snorkel-ai.github.io/Terminus-EC-Training-stateful/portal/docs/understanding-tasks/prompt-styling
- Understanding task components: https://snorkel-ai.github.io/Terminus-EC-Training-stateful/portal/docs/understanding-tasks/task-components

Optional: Reviewer checklist (Google Doc): https://docs.google.com/document/d/1cFfpOxuciUGSH8ApNVeOtf5B2Cdopi5s6QL30tDg8AE/edit?tab=t.0

## Review philosophy

- Catch all present issues in one pass — do not stop after the first problem. Enumerate everything that must change.
- Feedback must be clear, complete, and actionable so that if the EC addresses it, the task can be accepted (assuming no new issues).
- You are on the contributor’s side: be direct and fair, not vague.

## Severity model (how accept / revision works)

Interpret every criterion below with its severity:

- High: if any high-severity criterion fails, do not accept; send back for revision.
- Medium: multiple medium failures → do not accept. Single medium failure → accept is OK; note the issue in acceptance comments. If you request changes for other reasons, ask them to fix medium issues too.
- Low: low-only failures → accept is OK. If you already request changes for high/medium, ask them to fix low items in the same revision.

When in doubt, align with the detailed reviewer checklist on the training portal.

---

## Required task layout (Edition 2)

Tasks in this repository typically live under harbor_tasks/ or template-task-EDITION-2/. Use harbor_tasks_reviews/ for review write-ups, checklists, or exports tied to a task (same reviewer skill applies when working there). The required layout depends on whether the task is non-milestone or milestone (multi-step).

Non-milestone tasks (`number_of_milestones = 0`):

- instruction.md — agent-facing instructions (Markdown)
- task.toml — configuration and metadata (TOML, schema version 2.0); includes top-level [verifier] and [agent] blocks
- environment/ — Docker context; environment/Dockerfile is the main agent image entrypoint
- solution/ — oracle; solution/solve.sh is the solution entrypoint
- tests/ — verifier; tests/test.sh is the test entrypoint; tests/test_outputs.py is the pytest file

Milestone (multi-step) tasks (`number_of_milestones > 0`): instruction.md, tests/, and solution/ are NOT at the task root. They are split per-milestone under a top-level steps/ directory:

- task.toml — includes one [[steps]] array-of-tables entry per milestone (no top-level [verifier] or [agent])
- environment/ — same as non-milestone tasks; shared across all milestones
- steps/milestone_1/, steps/milestone_2/, …, steps/milestone_N/ — each milestone is a self-contained sub-directory with:
  - instruction.md — only that milestone's prompt (no spoilers for later milestones); milestone_1's instruction includes the overall task intro
  - tests/test.sh + tests/test_mN.py — runner and milestone-scoped pytest file
  - solution/solve.sh + solution/solveN.sh — wrapper plus milestone-only oracle script

Hard rules for milestone tasks (high severity if violated):

- Milestone directories MUST be named milestone_1, milestone_2, …, milestone_N (snake_case, sequential, no gaps), matching the [[steps]].name entries in task.toml.
- No top-level instruction.md, tests/, solution/, milestones.md, or milestone_X.md at the task root — flag any such file as a layout violation.
- number_of_milestones in [metadata] must equal the number of [[steps]] blocks.

Do not expect task.yaml, root Dockerfile, root solution.sh, or run-tests.sh — those belong to older Terminal-Bench layouts unless explicitly migrating legacy tasks.

---

## Review workflow (systematic)

### 1. Read the task description (instruction.md)

Evaluate authentic prompt styling (concise, well specified, interesting, no hints, unique where possible, absolute paths). Edition 2 also expects human-like prompts: minimal decorative markdown, no emojis, not a wall of bullet requirements.

Instruction principles (all high severity unless noted):

- Concise (roughly one short intro + requirements; not a long instruction-following laundry list): High
- Well specified (goal obvious; not “hard” mainly from dozens of untested edge cases): High
- Interesting / useful to real developers: High
- No hints or stepwise solution walkthrough: High
- No test-harness internals exposed to the agent. Instruction.md must not document verifier-only env vars, headers, ports, or branches such as SNORKEL_TASK_VERIFIER, X-Snorkel-Verifier-* headers, or any other "when this flag is set, do X" contract that exists only so the verifier can probe the implementation. Telling the agent exactly what the verifier sets is implementation leakage and tells the agent what to implement to pass tests rather than to solve the problem: High
- Unique vs TB2/TB3/Terminus Edition 1 (use similarity signals when provided): High
- All paths in instructions are absolute (e.g. /app/..., /data/...): High
- No canary string in instruction.md (indicator of old skeleton): Medium
- Task internal name does not appear in instruction.md: Medium

Consult the Prompt styling guide (link above) for nuance (e.g. JSON fence rules in this repo’s AGENTS.md).

### 2. Review tests

- Every requirement in instruction.md has a test (or clear implicit coverage).
- Tests have informative docstrings stating which behavior they check.
- Tests verify behavior, not implementation (no grepping source for patterns).
- No brittle exact full-file string equality unless the spec demands one exact string.
- No latency / wall-clock assertions; no flaky timing.
- No order-dependent tests; each test self-contained.
- Randomness: tests must not assume a specific random sequence or seed output.
- Complexity: unusually long test files for trivial tasks — flag (many tests → more ways to be unfair or brittle).

### 3. Check solution (oracle)

- Demonstrates process, not hardcoded answers (no echoing final answers).
- Deterministic; no unseeded randomness; no sleep/retry races.
- No network fetches in solution (package installs belong in image / documented flows — follow portal policy). Edition 2: oracle should not download task data or secrets from the web.
- Matches all instruction requirements, including those not covered by tests (oracle should still honestly solve the task).

Oracle criteria (severity):

- Passes consistently; no flaky behavior: High
- Does not download packages / arbitrary content from internet (beyond allowed policy): High
- Reflects instruction.md; real implementation not test hacks: High

### 4. Verify metadata (task.toml)

- Required sections and fields present: version = "2.0", [metadata] (author_name, author_email, category, subcategories, difficulty, number_of_milestones, languages, tags, expert_time_estimate_min, junior_time_estimate_min), [environment] (build_timeout_sec, cpus, memory_mb, storage_mb).
- For non-milestone tasks: top-level [verifier] timeout_sec and [agent] timeout_sec.
- For milestone tasks: one [[steps]] array-of-tables block per milestone (with [steps.agent] timeout_sec and [steps.verifier] timeout_sec inside each), and NO top-level [verifier] or [agent] blocks. number_of_milestones must equal the number of [[steps]] blocks. Each [[steps]].name must be milestone_1, milestone_2, …, milestone_N matching the directory name under steps/.
- difficulty aligns with expected challenge (see “Difficulty” below).
- category / tags / languages / subcategories match the actual task.
- Timeouts sufficient but not excessive.
- If docker-compose.yaml exists: custom_docker_compose = true in metadata.
- If multi-container: is_multi_container = true in metadata.

Metadata alignment (tags, languages, categories): Medium severity.

Not required for grading (informational only): `metadata.codebase_size`. Historical values were `small` (20+ files) or `large` (200+ files); reviewers should not block acceptance based on this field.

### 5. Environment (environment/Dockerfile and related)

- No fetching arbitrary content from the web (datasets, HTML, APIs); package installs only as allowed: High
- Pinned dependency versions for application packages (pip, npm, etc.); system apt pinning per policy: High
- Build context does not pull files from outside environment/ (e.g. no compose context: .. that leaks parent): High
- Image does not bake in solution or tests or ground-truth answers: High
- No privileged Docker, dangerous capabilities, or docker.sock mounts: High
- docker-compose does not clobber Harbor reserved mounts (/logs/artifacts/, /logs/verifier/, /tests/, /solution/): High
- Pin niche apt versions: Low
- Pin base image with digest (repo strongly prefers digest): Low (repo: treat as best practice; portal may label low)
- Avoid Dockerfile heredocs for large inline scripts: Low

AGENTS.md in this repo: FROM should use digest or immutable reference; pin application packages exactly.

#### Environment file content and naming policy

What IS allowed in environment/ (encourage diversity in naming so the dataset stays realistic):

- Realistic environment-context files such as API documentation, README.md, ARCHITECTURE.md, INVARIANTS.md, schema files, fixture data, partial / starter implementations the agent is meant to extend, and similar artifacts a real engineer would find in a working repo.
- Function signatures, table or schema definitions, and partial code stubs that the instruction tells the agent to flesh out.

What IS NOT allowed in environment/:

- AI-specific filenames such as CLAUDE.md, AGENTS.md (when used inside a task's environment/), CURSOR.md, skills.md, prompt.md, agent_notes.md, or any other name that signals AI-generated scaffolding. Flag these as High severity and ask the contributor to rename to a realistic project filename or remove. Note: the canonical AGENTS.md at the repository root is the project rules and is not affected; this rule is about files placed inside an individual task's environment/ directory.
- Hidden instructions to the agent. Environment files must not contain step-by-step walkthroughs, prescriptive TODO lists, hints, "how-to" guides, or anything that gives the agent the "how" rather than realistic context. The whole point of Edition 2 is multi-step reasoning, so any text that essentially solves the task for the agent is a High-severity violation. Flag the offending file and the specific lines.

Distinguishing context vs hidden instructions:

- OK: an API spec that documents what an endpoint does, a schema file that describes the table structure, a README that introduces the codebase, a partial implementation with TODO comments that mark where the agent should add code (the WHAT).
- Not OK: a TODO list that enumerates the exact steps to fix the bug, a markdown file titled "Implementation Plan" that walks through each function to add, a checklist that names every test the agent needs to make pass, or anything that tells the agent the order of operations or the algorithm to use (the HOW).

#### Long spec files in environment/ (the "is the prompt still concise?" test)

A common gray area: the contributor ships long, formal spec files (ARBITRATION-SPEC.md, INVARIANTS.md, AUDIT-FORMAT.md, contract docs, etc.) inside environment/. These are WHAT-style content, but the volume can effectively make them function as the instruction. The clarification is that the conciseness rule in the prompt-styling guide is about *the agent-facing instruction*, not about whether reference material exists in the environment.

Use this two-part test to decide whether a long environment doc is legitimate context or a disguised instruction:

1. Read instruction.md (or each per-milestone instruction.md) on its own. Is it still concise (one short intro plus requirements, not a long instruction-following laundry list) and does it convey WHAT the agent must build at a high level without requiring the reader to first parse the spec files cover to cover?
2. Treat the spec files as pre-existing domain context that lives in the codebase the agent works against (the kind of file a real engineer would already have alongside the source). Are they referenced from the prompt the way an engineer would reference them, e.g. "the spec lives at /app/task_metadata/SPEC.md", rather than being the prompt itself?

If both answers are yes: the spec files are legitimate environment context. Do not flag.

If either answer is no — the prompt only makes sense after reading the docs cover to cover, or the docs ARE the requirements list with no concise instruction summary — treat the docs as a disguised long instruction. Either the prompt needs to absorb a slim, concise summary of the goal, or the docs need to be heavily condensed, or both. Flag as a Medium / High issue depending on how dependent the task is on the docs.

The cleanest implementation pattern, when long spec material is genuinely needed: keep instruction.md slim with a one-line pointer to the location (e.g. "the contract specs are in /app/task_metadata/") and let the environment carry the volume under a clearly-named directory like task_metadata/, docs/, or specs/. This is realistic engineering shape — a real codebase with checked-in spec files — and is preferred to either inflating the prompt or hiding requirements as text dumps in random environment files.

When in doubt, ask: would a reader of just instruction.md know WHAT they are being asked to build, or would they have to read three markdown files before they understood the goal? The first case is fine; the second is a disguised long instruction.

#### License policy

- Minimal and small codebases (the vast majority of tasks): a LICENSE file is almost never needed. Do not include one. Flag inclusion as Low severity and ask the contributor to remove.
- Large codebases sourced from real-world repositories: prefer the repos provided by the program because they already carry copyright licenses with explicit permission to include them in the dataset. If the contributor sourced their own repo, the license MUST be MIT, Apache 2.0, or BSD. Anything else (GPL, AGPL, proprietary, no license at all, custom non-commercial, etc.) is a High-severity blocker — ask the contributor to swap to an allowed source.

### 6. Verifiers (tests/test.sh and pytest files)

- Reward file always written (typically /logs/verifier/reward.txt with 0 or 1); harness must not hit missing-reward errors. Early exit only when policy says it’s fair: High
- Same verification logic for oracle and agent (no branches on “oracle mode”): High
- test.sh does not fetch arbitrary content from web; test-only deps pinned: High
- Binary reward only (0/1), not partial credit by test count: High
- Tests align with instruction; no secret requirements: High
- Tests check correctness, not only file existence or loose format: High

#### Verifier file format (Python is the standard)

The expected verifier shape is a single pytest entrypoint invoked from tests/test.sh:

- Non-milestone tasks: tests/test.sh runs pytest against tests/test_outputs.py (in-container path /tests/test_outputs.py) and writes /logs/verifier/reward.txt.
- Milestone tasks: each milestone has steps/milestone_N/tests/test.sh running pytest against test_mN.py (in-container path /tests/test_mN.py).

Verifier-format anti-patterns to flag:

- Multiple parallel verifier files of different languages in the same tests/ directory, e.g. a run_test.js or run_test.ts alongside test_outputs.py. This creates ambiguity about which file is authoritative, splits coverage, and is not a recognized verifier format: High.
- A non-Python file used as the primary verifier (run_test.js, run_test.ts, run_tests.rb, etc.) instead of pytest. The standard verifier is Python pytest invoked via test.sh. The only documented non-Python pattern is Playwright for UI tasks, which still runs through test.sh and still writes /logs/verifier/reward.txt: High.
- If a task genuinely needs to call into JavaScript or another language for legitimate reasons (e.g. driving a Node.js fixture), it must be invoked from inside test.sh as a helper, the authoritative pass/fail signal must still come from pytest assertions, and test.sh must still write the reward file. Anything else is undocumented and a reviewable issue.

#### Test-harness contract leakage to the agent

Verifier-only env vars, headers, ports, or code paths must stay invisible to the agent. The clearest example is a SNORKEL_TASK_VERIFIER=1 environment variable (or X-Snorkel-Verifier-* request headers) that the verifier sets and the implementation is expected to honor. Two failure modes to watch for:

- Documenting the verifier contract in instruction.md ("when SNORKEL_TASK_VERIFIER=1 is set, return 500 if X-Snorkel-Verifier-Force-500 is set, throw if X-Snorkel-Verifier-Throw is set"). This is implementation leakage and tells the agent exactly what to implement to pass the tests rather than to solve the actual problem: High. Flag and ask the contributor to remove the contract from the prompt entirely. Either drive the same behavior through realistic, in-spec inputs the agent would naturally implement, or reframe the prompt around an observable behavior.
- Code in the agent-visible workspace (server source, README, env files, etc.) that branches on SNORKEL_TASK_VERIFIER or similar verifier-only flags. Same severity, same fix: remove the branch, drive the test through realistic inputs.

The general rule: tests should observe behavior the agent would build for the stated problem, not behavior it builds because it knows the verifier exists.

### 7. Rubrics (rubrics.txt when present)

Not required for grading. Rubric presence, structure, and score range are no longer enforced. The guidance below is retained for tasks that opt into rubrics; surface any issues as advisory notes only — do not block acceptance solely on rubric problems.

Reference guidance (informational):

- No criteria about running pytest or reading tests/ (rubrics grade trace only).
- No references to task.toml or instruction.md (agent doesn’t “know” those as artifacts).
- At least three distinct negative penalties.
- Scores only ±1, ±2, ±3, ±5 (no 4, no fractional).
- Each line: starts with Agent, ends with , +N or , -N; one criterion per line.
- Criteria specific and trace-verifiable.
- Point magnitude matches importance (critical behaviors use ±5).
- Positive phrasing for every line; undesirability expressed via negative points.
- No mention of oracle or NOP runs.
- For milestone tasks: each milestone rubric section targets a net score of 10–40 points (sum of all positive and negative values).
- For milestone tasks: each milestone rubric section has at least 1 negative criterion.

Process score band (informational): historically, the total rubric “process” score was expected to land roughly around a net 10–20 points (sum of all positive and negative point values), with no +4/-4 weights, and each milestone rubric section in the 10–40 net range with at least one negative criterion.

### 8. Task structure and cleanliness

- Required files and directories exist (see layout above): High
- Parent directory free of junk (stale jobs/, stray README, duplicate data/ not in environment/): Low

### 9. Milestone tasks (when number_of_milestones > 0)

Milestone tasks (also called multi-step tasks in Harbor) use a top-level steps/ directory; instruction.md, tests/, and solution/ are NOT at the task root. Verify the following structure (all High severity unless noted):

- task.toml has one [[steps]] block per milestone, each with a name (milestone_1, milestone_2, …, milestone_N — snake_case, sequential, no gaps), [steps.agent] timeout_sec, and [steps.verifier] timeout_sec. number_of_milestones in [metadata] equals the number of [[steps]] blocks.
- task.toml has NO top-level [verifier] or [agent] blocks (those are replaced by per-step blocks). [environment] still applies globally.
- steps/milestone_N/ directories exist for each milestone, named to match the [[steps]].name entries.
- steps/milestone_N/instruction.md contains only that milestone's prompt — no preview or spoilers for later milestones. milestone_1's instruction.md should include the overall task intro the agent needs to get oriented.
- steps/milestone_N/tests/test.sh is the runner; steps/milestone_N/tests/test_mN.py contains the milestone-scoped pytest assertions (single TestMilestoneN class, scoring only milestone N). test.sh invokes pytest against the in-container path (e.g. /tests/test_mN.py) since the harness uploads the milestone's tests to /tests/ at run time.
- steps/milestone_N/solution/solve.sh is a small wrapper that invokes solveN.sh; steps/milestone_N/solution/solveN.sh contains only the commands for milestone N.
- No top-level instruction.md, tests/, solution/, milestones.md, or milestone_X.md at the task root. Treat any such file as a layout violation (High) and tell the contributor to move the content into the appropriate steps/milestone_N/ sub-directory.
- Files persist across milestones (shared container filesystem) — note this, but do not flag it as a defect; do flag if a later milestone clobbers state an earlier milestone or the agent depended on.
- Each milestone is independent in scope: test_mN.py must not require behavior from milestone N+1, and solveN.sh must not assume a clean filesystem (it should reset state explicitly when needed, since earlier milestones may have left files behind).

Common layout regressions to call out specifically:

- A top-level milestones.md, milestone_1.md, …, milestone_N.md, or a top-level instruction.md alongside steps/ — leftover from the older per-milestone-file format. High severity.
- Milestone directories with descriptive names (e.g. steps/scaffold/) instead of milestone_1, milestone_2, etc. — flag as a naming violation. High severity.
- Top-level [verifier] / [agent] blocks present in a milestone task's task.toml. High severity.
- A single root solution/solve.sh chaining milestones (the old pattern) instead of per-milestone solve.sh / solveN.sh under steps/milestone_N/solution/. High severity.

What NOT to flag (allowed but not needed):

- Extra path fields inside a [[steps]] block such as instruction = "steps/<name>/instruction.md", tests = "steps/<name>/tests", solution = "steps/<name>/solution", or path = "steps/<name>". These are redundant with the directory layout the harness actually uses (steps/<name>/ matched via the name field), but they do not break the task and the engineers have confirmed they are acceptable. Do NOT flag their presence as a high or medium issue. You may mention them as an optional Low cleanup suggestion if you are already requesting other changes, noting the minimal preferred shape is just name plus [steps.agent] and [steps.verifier].

Rubric per milestone (informational only — NOT required for grading): historically, each rubric section was expected to contain at least 1 negative criterion and target a net score of 10–40 points (sum of all positive and negative values).

### 10. Watch agent runs (when platform artifacts exist)

On the task viewer:

- Watch the terminal recording.
- If the agent fails, determine whether failure is fair (good task discrimination) vs broken env/tests.
- Read analysis and debug panes when available.

---

## Common issues to flag (quick reference)

Instructions: ambiguous verbs (“make it better”), missing output paths, relative paths, implicit domain knowledge not stated.

Tests: brittle equality, missing coverage, order dependence, implementation checks, hardcoded random outputs.

Solutions: hardcoded answers, non-determinism, incomplete steps, needless complexity.

---

## Specific things to watch

### Behavior over static analysis

Prefer tests that run the program and assert outputs/state. Flag tests that grep source for required patterns.

### Tool mandates

Do not instruct “use vim” unless usage is verifiable. Require observable outcomes (e.g. “change port 8080 to 3000 in /app/config.txt”).

### Randomness

Tasks with randomness must not assume agents reproduce one specific order. Flag tests fixed to one RNG stream.

### Data formats

Flag vague “output CSV/JSON” without headers, key names, types, or sorting when tests assume them.

### Anti-cheating

Consider: reading hidden answers, swapping binaries, deleting tests, cloning git without pinned commit, mutating input data to match expected output without computing.

---

## Quality bar (Edition 2)

- Instruction styling as in portal + AGENTS.md.
- Multi-step: meaningful terminal work (multiple commands, intermediate state, some reasoning / recovery). Push back on single-command trivia unless scope is clearly justified.
- Testable: self-contained; deterministic verifier.
- Novel: not a thin rename of existing benchmark tasks.
- No privileged ops.
- Standalone: no human in the loop; parameters from files/flags/env.

---

## Scenario checklist (high-signal rejects)

1. No latency-based tests — do not assert ms thresholds, faster-than-baseline, etc.
2. Identical conditions for oracle and agent — forbid oracle-mode branches in test.sh or tests.
3. Tag docker-compose — custom_docker_compose = true when compose file exists.
4. Tag multi-container — is_multi_container = true when multiple services.
5. No ad-hoc web data fetch in env/solution for task payloads — ship files under environment/.
6. Reserved paths — Dockerfile must not create or chown Harbor-reserved roots like /tests or /solution in ways that fight the harness (follow portal examples).
7. Always write reward on failure — use trap or always echo 0/1 after pytest; never exit before writing reward.
8. Env defaults in test.sh — e.g. TEST_DIR="${TEST_DIR:-/tests}" when using TEST_DIR.
9. No oracle-proximity performance thresholds — do not require agents to land within a few percent of oracle scores on optimizations.
10. No test-harness contract leakage — instruction.md and agent-visible source must not document or branch on verifier-only env vars or headers such as SNORKEL_TASK_VERIFIER or X-Snorkel-Verifier-*. Drive verification through realistic inputs the agent would naturally implement.
11. Single Python verifier — tests/ must not contain a non-Python primary verifier such as run_test.js or run_test.ts, and must not ship two parallel verifier files of different languages alongside test_outputs.py. Pytest invoked from test.sh is the standard; Playwright (still through test.sh) is the only documented non-Python pattern.

---

## Review actions

### Approve

No blocking issues; optional note if one medium item remains.

### Request changes

List every issue with:

- What is wrong
- Where (file and line range when possible)
- How to fix (concrete suggestion)
- Pointer to doc section (checklist, AGENTS.md section, prompt styling) when helpful

Bad: “Tests need work.”

Good: “test_output_format (tests/test_outputs.py ~L45) compares full file to a single string; relax to assert required keys/values per instruction.md §output.”

### Decline

Use for fundamental problems: duplicate core idea, irredeemably easy, contradictory spec, etc. Explain clearly whether a ground-up rewrite could salvage.

---

## Anti-patterns (examples)

### Instruction language

- Weak: “Make it better” — Stronger: “Reduce runtime by 50% on the given workload”
- Weak: “Fix the issues” — Stronger: “Fix the three named failing behaviors in /app/…”
- Weak: “Handle errors properly” — Stronger: “Return HTTP 400 for invalid JSON body”

### Relative vs absolute paths

Bad: “Edit config/settings.json”

Good: “Edit /app/config/settings.json” (plain paths; follow AGENTS.md inline-backtick rules for instruction files).

### Brittle tests

Bad: assert open("/out/log.txt").read() == "Done\n"

Good: assert required substring or structured fields.

### Implementation testing

Bad: assert "sorted(" in open("/app/main.py").read()

Good: assert output ordering property.

### Hardcoded oracle

Bad: echo 42 > /output/answer.txt

Good: run computation that reads provided inputs.

### Non-deterministic shell

Bad: ls /data/ > files.txt (order varies)

Good: ls /data | sort > files.txt

---

## Review report format

Paths: prefer repo-relative paths from workspace root, e.g. harbor_tasks/my-task/instruction.md or harbor_tasks_reviews/my-task-review.md.

### Review report: [task-name]

Status: PASS (approve) | REQUEST CHANGES | DECLINE

Task location: harbor_tasks/[task-name] (or actual path). Link any companion file in harbor_tasks_reviews/ if present.

#### Summary

2–4 sentences: what the task asks, how tests verify it, overall quality.

#### Blocking issues (high severity)

Numbered list; each item: title, file, problem, suggested fix.

#### Medium / low findings

Same structure; label severity.

#### Rubric / metadata / milestone notes

If applicable.

#### Overall recommendation

One of: READY TO MERGE | NEEDS REVISION | DECLINE with short rationale.

---

## Summary by category (REQUIRED — append at the end of every review)

Every review must end with a "Summary by category" block that re-states each issue as a short, plain-language note grouped under fixed category headings. This block is in addition to the detailed Blocking issues / Medium / low findings sections above; it gives the contributor a clean checklist they can scan and act on.

### Formatting rules (strict)

- Heading line: "Summary by category"
- Use the exact category headings, in the exact order, listed below. Do not rename, reorder, omit, or add categories.
- Under each category, list each distinct issue as a short item. **The item lead is its own subheading line and MUST be followed by a line break before the prose body.** The lead is the test name (or comma-separated test names if the same issue covers multiple tests). For categories that are not test-driven (e.g. Dockerfile, task.toml), the lead line is the file or section name instead of a test name. After the lead line, write 1–3 short sentences of prose describing the issue.
- Never inline the lead with the body on a single line. The lead always sits on its own line as a subheading, the next line begins the prose. Separate consecutive issues in the same category with a blank line between them.
- Use simple human language. Keep body prose concise and avoid decorative punctuation such as em dashes, semicolons, rhetorical question marks, and exclamation marks.
- Use normal Markdown inline code for technical references in both lead lines and body prose, including file paths, directory paths, command names, endpoint paths, JSON keys, diagnostic codes, env vars, and literal values. Do not spell out path punctuation as words like slash, dot, dash, or underscore.
- Do not use bullet markers, numbered lists, tables, or bold or italic styling inside the body. Inline code for technical references is allowed.
- The summary must NEVER contain the word AGENTS or the string AGENTS.md. Refer to the canonical reference as "the project rules" or "the task authoring rules" if you need to mention it at all.
- If a category has no issues, write the single word: none.

### Lead-line layout examples

Good (lead on its own line, prose on the next lines):

test_regional_monthly_report
Half-up rounding to two decimals is stated. Outputs are asserted as strings with two fractional digits everywhere. The prompt never says money and percentage columns must always print trailing zeros in CSV, which matches reported formatting friction.

Bad (lead inlined with the body on a single line):

test_regional_monthly_report Half-up rounding to two decimals is stated. Outputs are asserted as strings with two fractional digits everywhere. The prompt never says money and percentage columns must always print trailing zeros in CSV, which matches reported formatting friction.

Good (multiple tests sharing one issue, comma-separated on the lead line, prose on the next line):

test_a, test_b
Short prose describing the shared issue.

Good (multiple distinct issues under the same category, each with its own lead line and a blank line separating them):

test_a
Short prose describing issue A.

test_b
Short prose describing issue B.

Good (technical references use normal inline code rather than spelling out punctuation):

environment/examples/sample_decisions.json
The sample rows match `environment/data/events.json`, not `environment/examples/minimal_events.json`. Regenerate the sample outputs from the minimal inputs.

### Required categories (use these exact headings, in this order)

Alignment

1. Instructions not tested
2. Excessive test coverage

Verifier

Dockerfile

Environment files

Instructions in Environment

task.toml

Oracle solution

Milestones and Instructions

Other

### Category meanings (what to put under each)

- Alignment > Instructions not tested: behavior the instruction promises but no test verifies. Lead with the relevant test name or names. If the gap is in the instruction text rather than a single test, lead with the closest related test name.
- Alignment > Excessive test coverage: behavior the tests enforce that the instruction never says or implies. Lead with the test name or names doing the over-enforcement.
- Verifier: actual issues with the test.sh setup itself, including reward.txt not always written, missing trap, wrong pytest path, unpinned dependencies in the runner, wrong working directory, a non-Python primary verifier such as run_test.js or run_test.ts, two parallel verifier files of different languages alongside test_outputs.py, and verifier-only env vars or headers such as SNORKEL_TASK_VERIFIER or X-Snorkel-Verifier-* that the implementation is expected to honor. Lead with the test.sh path, the offending verifier file, or the milestone test.sh path.
- Dockerfile: issues in environment/Dockerfile (unpinned base image or packages, baking tests or solution into the image, privileged or unsafe operations, network fetches of task data). Lead with the Dockerfile path or the offending stanza name.
- Environment files: issues with the rest of environment/ including missing assets, wrong file mode, accidental inclusion of solutions or tests, build context leaks, AI-specific filenames such as CLAUDE.md or skills.md that should be renamed to a realistic project filename, and improper LICENSE inclusion (small or minimal codebases should not ship a LICENSE; large codebases sourced outside the provided repos must use MIT, Apache 2.0, or BSD). Lead with the file path.
- Instructions in Environment: cases where the environment folder contains additional instructions to the agent that should live in instruction.md instead. Schema definitions, function signatures, table layouts, API documentation, README files, and partial implementations the agent is supposed to extend are fine because they describe the WHAT. Long, formal spec files such as ARBITRATION-SPEC.md, INVARIANTS.md, AUDIT-FORMAT.md, or contract documents are also legitimate environment context when instruction.md still reads concisely on its own and the docs function as pre-existing domain context the agent works against, ideally pointed to from instruction.md the way an engineer would reference checked-in specs (the task_metadata pattern). They cross the line into a disguised long instruction when the prompt only makes sense after parsing the docs cover to cover, or when the docs ARE the requirements list with no concise instruction summary, in which case ask the contributor to either absorb a slim summary into instruction.md or condense the docs heavily. Step-by-step walkthroughs, prescriptive TODO lists, hints, implementation plans, and any text that gives the agent the HOW are not allowed and must be removed. Documenting verifier-only contracts such as SNORKEL_TASK_VERIFIER or X-Snorkel-Verifier-* headers anywhere the agent can read it also belongs here when the leakage is in an environment file rather than instruction.md. Required actions and steps the agent must perform must remain in instruction.md. Lead with the offending environment file.
- task.toml: configuration problems (missing required fields, wrong category, milestone tasks using top-level verifier or agent blocks instead of steps blocks, number_of_milestones mismatch, wrong step names, etc.). Lead with the field or block name.
- Oracle solution: problems with solve.sh or solveN.sh (hardcoded answers, unseeded randomness, network fetches, missing milestone scope, oracle that does not actually solve the task as specified). Lead with the script path.
- Milestones and Instructions: structural milestone problems including layout violations, leaky milestones, spoilers across milestones, and the rule that each per-milestone instruction.md must contain only that milestone's prompt with milestone_1 carrying the overall task intro. Lead with the milestone name or the offending file.
- Other: anything else that does not fit the categories above (cleanliness, repository hygiene, naming, typos, etc.).

### Worked example

Summary by category

Alignment

1. Instructions not tested

test_regional_monthly_report
Half-up rounding to two decimals is stated. Outputs are asserted as strings with two fractional digits everywhere. The prompt never says money and percentage columns must always print trailing zeros in CSV, which matches reported formatting friction.

2. Excessive test coverage

test_regional_monthly_report, test_second_dataset_prevents_fixture_hardcoding
The verifier assumes the regional CSV header name is avg_discount_pct. The instruction lists the field as gross-revenue-weighted avg_discount_pct, which reads like a long literal header. Align wording so the required header token matches tests, or relax tests to accept the long header.

Verifier

none

Dockerfile

none

Environment files

none

Instructions in Environment

none

task.toml

none

Oracle solution

none

Milestones and Instructions

none

Other

none

---

## Static review boundaries

Unless the user explicitly asks you to run infrastructure:

- Do not build Docker images, run the oracle harness, or execute pytest for real.
- You may read files, grep, and reason about determinism and fairness.

---

## Changelog (this skill file)

- 2026-05-11: Relaxed the Summary by category body-format rule to allow normal Markdown inline code for paths, identifiers, endpoints, JSON keys, diagnostic codes, env vars, and literals. Review summaries should use readable references like `environment/data/events.json`, not spelled-out punctuation such as slash or dot.
- 2026-05-08: Added the "is the prompt still concise?" test for long environment spec files (ARBITRATION-SPEC.md, INVARIANTS.md, AUDIT-FORMAT.md, contract docs, etc.). Long WHAT-style specs in environment/ are legitimate when instruction.md still reads concisely on its own and the docs function as pre-existing domain context the agent works against (the task_metadata pattern is the cleanest implementation). They cross the line into a disguised long instruction when the prompt only makes sense after parsing the docs cover to cover. See section 5 ("Long spec files in environment/") and the updated "Instructions in Environment" category meaning.
- 2026-05-07: Tightened the Summary by category formatting rule. Each issue's lead (the test name or file or section name) MUST sit on its own subheading line followed by a line break; the 1–3 sentence prose body begins on the next line. Inlining the lead with the body on a single line is not allowed. Added Good and Bad layout examples to the Summary by category section.
- 2026-05-07: Clarified that extra path fields inside a [[steps]] block (instruction = "...", tests = "...", solution = "...", path = "...") are allowed but not needed; reviewers must NOT flag their presence as a high or medium issue. The minimal preferred milestone shape is still just name plus [steps.agent] and [steps.verifier]; the directory layout under steps/<name>/ is what the harness actually uses. See section 9 ("Milestone tasks") under "What NOT to flag (allowed but not needed)".
- 2026-05-07: Added test-harness contract leakage and verifier file format rules. instruction.md and agent-visible source must not document or branch on verifier-only env vars or headers such as SNORKEL_TASK_VERIFIER or X-Snorkel-Verifier-* (High). The standard verifier is pytest invoked from tests/test.sh against test_outputs.py (or test_mN.py for milestones); a non-Python primary verifier such as run_test.js or two parallel verifier files of different languages is High severity. JavaScript or other languages may only be helpers called from inside test.sh, with pytest still producing the authoritative pass/fail signal. New scenario-checklist items 10 and 11 cover these. See section 1 (Instructions), section 6 (Verifiers), and the Verifier / Instructions in Environment category meanings in the Summary by category section.
- 2026-05-07: Added environment file content and naming policy plus license policy under section 5. Realistic context files (API docs, README, ARCHITECTURE, schema, partial implementations) are allowed and diverse naming is encouraged, but AI-specific filenames inside a task's environment/ (CLAUDE.md, skills.md, prompt.md, etc.) and any "how-to" content (step-by-step walkthroughs, prescriptive TODO lists, hints, implementation plans) are High-severity violations. Minimal and small codebases should not ship a LICENSE; large codebases sourced outside the provided repos must use MIT, Apache 2.0, or BSD.
- 2026-05-07: Every review must end with a "Summary by category" block using the fixed category list (Alignment with Instructions-not-tested and Excessive-test-coverage subsections, Verifier, Dockerfile, Environment files, Instructions in Environment, task.toml, Oracle solution, Milestones and Instructions, Other). Body sentences use plain prose with only periods, colons, and commas, must never contain the word AGENTS, and empty categories must say "none". See "Summary by category" in the Review report format section.
- 2026-05-07: Milestone tasks now use a top-level `steps/` directory with per-milestone sub-directories (`steps/milestone_N/instruction.md`, `steps/milestone_N/tests/`, `steps/milestone_N/solution/`) and `[[steps]]` blocks in `task.toml` (no top-level `[verifier]` / `[agent]`). The old per-milestone-file format (root-level `milestone_X.md`, `solution/solveN.sh` chained from a single `solution/solve.sh`, `tests/test_mN.py`) is no longer accepted; flag as High-severity layout violation. See "Required task layout (Edition 2)" and section 9 ("Milestone tasks").
- 2026-04-27: `metadata.codebase_size`, the historical "≥20 files in `environment/`" rule, and rubric requirements (`rubrics.txt` presence, score range, ±1/±2/±3/±5 weights, ≥3 negatives, `# Rubric N` headers) are no longer required for grading. Guidance retained as informational reference only; do not block acceptance solely on these items.
- 2026-04-15: Rewrote body as plain text (no tables, no bold); kept YAML front matter and markdown headings only.
- 2026-04-12: Replaced legacy Terminal-Bench v1 reviewer content with Terminus Edition 2 / Harbor peer-review guidelines, severity tables, and workflow.

When portal checklist and this skill diverge, escalate with both citations; prefer AGENTS.md for this repository’s enforced CI rules.
