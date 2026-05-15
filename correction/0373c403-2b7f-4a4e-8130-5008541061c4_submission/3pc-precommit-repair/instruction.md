# Three-Phase Commit (3PC) Log Repair — Canonical, Minimal

You are given a write-ahead log for a simplified distributed 3PC system.
The log contains multiple transactions, possibly interleaved across nodes.

The log may contain:
- missing records (crash)
- duplicated records
- out-of-order or repeated LSNs (treat as opaque; **process in file order**)
- malformed lines

Your job: compute the **canonical minimal repair** of the **valid prefix**.

---

## Input format

Each non-empty non-comment line:

<lsn> <node> <tx> <op> [arg]

- `<lsn>`: integer (not required to be monotonic; ignore for ordering)
- `<node>`: `c0` (coordinator) OR participant `p[1-9][0-9]*`
- `<tx>`: transaction id `[a-z0-9]{1,12}`
- `<op>`:
  - `BEGIN`
  - `PREPARE <plist>` (coordinator only)
  - `VOTE <yes|no>` (participants only)
  - `PRE-COMMIT` (coordinator only)
  - `ACK-PRECOMMIT` (participants only)
  - `DECIDE <commit|abort>` (coordinator only)
  - `ACK <commit|abort>` (participants only)
  - `END` (coordinator only)

`<plist>` is comma-separated participant ids, e.g. `p1,p2,p10` (no spaces).

Malformed line ⇒ **hard cutoff**: ignore that line and everything after it. Process all valid records up to (but not including) the first malformed line.

---

## Processing algorithm

1. **Parse input**: Process lines in file order. Stop at first malformed line (hard cutoff). Collect all valid records.
2. **Group by transaction**: Group collected records by transaction ID.
3. **Validate each transaction**: For each transaction, validate records in file order. Mark as BAD if any violation found.
4. **Repair non-BAD transactions**: For transactions that are NOT BAD, apply repair rules.

**CRITICAL**: Only non-BAD transactions receive repairs. If a transaction is marked BAD during validation, skip all repair steps for that transaction.

---

## 3PC rules (per transaction)

### Roles
- Coordinator is always `c0`.
- Participants are all nodes listed in `PREPARE <plist>` for that tx.

### Allowed sequences (file-order based)
1. `c0 BEGIN` must appear before any other record for that tx.
2. `c0 PREPARE plist` may appear once. This defines the participant set.
3. Each participant in plist may emit at most one `VOTE yes|no`, but only after PREPARE.
4. `c0 PRE-COMMIT` may appear at most once, only after PREPARE and only if all participants in plist have VOTE yes (in the prefix up to PRE-COMMIT). Otherwise it's a protocol violation.
5. Each participant in plist that voted yes may emit at most one `ACK-PRECOMMIT`, but only after PRE-COMMIT.
6. `c0 DECIDE commit|abort` may appear at most once, only after PRE-COMMIT.
7. If coordinator decides `commit`, then **every participant in plist must have VOTE yes and ACK-PRECOMMIT** (in the prefix up to DECIDE). Otherwise it's a protocol violation.
8. If any participant votes `no`, the only valid decision is `abort` (and PRE-COMMIT must not appear).
9. `pX ACK <commit|abort>` may appear at most once per participant, only after DECIDE, and its decision must match DECIDE.
10. `c0 END` may appear once, only after DECIDE.

Duplicates are allowed only if they are **exact repeats** of a previously seen record for the same tx/node/op/arg; otherwise it's a conflict.

---

## Validation rules (check in this order for each record)

For each transaction, process records in file order and check **in this exact order**:

1. **Exact duplicates**: If exact same (node, op, arg) seen before, skip (allowed). This check happens FIRST, before any other validation.

2. **Missing BEGIN**: If this is the first record for the transaction and it's not `c0 BEGIN`, mark `BAD_MISSING_BEGIN` and stop processing this transaction.

3. **Role check**: 
   - Coordinator (`c0`) emits VOTE/ACK/ACK-PRECOMMIT → `BAD_ROLE`
   - Participant (`p*`) emits BEGIN/PREPARE/PRE-COMMIT/DECIDE/END → `BAD_ROLE`
   - Node is neither coordinator nor participant → `BAD_ROLE`

4. **Operation-specific validation** (check in this order for each operation):

   **BEGIN**:
   - If BEGIN already seen (non-exact duplicate) → `BAD_CONFLICT`

   **PREPARE**:
   - If PREPARE already seen:
     - If arg matches previous plist → exact duplicate (already handled in step 1)
     - If arg differs → `BAD_ORDER` (different participant list)
   - If BEGIN not seen → `BAD_MISSING_BEGIN`
   - If plist is empty or invalid → `BAD_ORDER`
   - If plist has duplicates → `BAD_ORDER`

   **VOTE**:
   - If PREPARE not seen → `BAD_ORDER`
   - If node not in plist → `BAD_ORDER`
   - If arg not "yes" or "no" → `BAD_ORDER`
   - If node already voted with different value → `BAD_CONFLICT` (conflicting vote)

   **PRE-COMMIT**:
   - If PREPARE not seen → `BAD_ORDER`
   - If PRE-COMMIT already seen → `BAD_CONFLICT` (duplicate PRE-COMMIT)
   - **Check for NO votes FIRST** (takes precedence): if any participant in plist voted "no" → `BAD_ORDER`
   - If not all participants in plist have voted "yes" → `BAD_PROTOCOL`

   **ACK-PRECOMMIT**:
   - If PREPARE not seen → `BAD_ORDER`
   - If PRE-COMMIT not seen → `BAD_ORDER`
   - If node not in plist → `BAD_ORDER`
   - If node already ACK-PRECOMMIT → `BAD_CONFLICT` (duplicate ACK-PRECOMMIT)
   - If node did not vote "yes" → `BAD_ORDER`

   **DECIDE**:
   - If PREPARE not seen → `BAD_ORDER`
   - If PRE-COMMIT not seen → `BAD_ORDER`
   - If arg not "commit" or "abort" → `BAD_ORDER`
   - If DECIDE already seen with different value → `BAD_CONFLICT` (conflicting decision)
   - If arg is "commit": check protocol → if not all participants voted "yes" OR not all have ACK-PRECOMMIT → `BAD_PROTOCOL`

   **ACK**:
   - If PREPARE not seen → `BAD_ORDER`
   - If DECIDE not seen → `BAD_ORDER`
   - If node not in plist → `BAD_ORDER`
   - If arg not "commit" or "abort" → `BAD_ORDER`
   - If arg doesn't match DECIDE → `BAD_ORDER`
   - If node already ACKed with different value → `BAD_CONFLICT` (conflicting ACK)

   **END**:
   - If DECIDE not seen → `BAD_ORDER`
   - If END already seen → `BAD_CONFLICT` (duplicate END)

**Error type precedence**:
- `BAD_CONFLICT`: Used when the same operation appears multiple times with conflicting values, or when a duplicate operation (non-exact) is detected. Examples: duplicate BEGIN, duplicate PRE-COMMIT, conflicting VOTE (same node, different vote), conflicting DECIDE (different decision), duplicate ACK-PRECOMMIT, conflicting ACK (same node, different decision), duplicate END.
- `BAD_ORDER`: Used for ordering violations, missing prerequisites, wrong timing, or operations appearing in invalid sequence. Examples: PREPARE with different plist, PRE-COMMIT after NO vote, operations before prerequisites, invalid arguments.
- `BAD_PROTOCOL`: Used for protocol violations where the operation is in the right order but violates 3PC protocol rules. Examples: PRE-COMMIT without all yes votes, DECIDE commit without all ACK-PRECOMMIT.

**CRITICAL**: If a transaction is marked BAD at any point, **do not apply any repairs** to it. Only non-BAD transactions receive repairs.

---

## Repair rules (minimal, deterministic)
For each non-BAD tx in valid prefix:

You may insert only these records:
- `INS <tx> PRE-COMMIT`  (coordinator)
- `INS <tx> ACK-PRECOMMIT <participant>`
- `INS <tx> DECIDE abort`  (coordinator)
- `INS <tx> ACK <commit|abort> <participant>`
- `INS <tx> END`

Repairs to perform (minimal):
1. If the tx has `c0 BEGIN` and `c0 PREPARE ...` and all participants voted yes, but **no PRE-COMMIT**, insert exactly one:
   - `INS <tx> PRE-COMMIT`
2. After PRE-COMMIT exists (original or inserted), for every participant in the tx's plist that has a `VOTE yes` record in the valid prefix, if it lacks an ACK-PRECOMMIT, insert:
   - `INS <tx> ACK-PRECOMMIT <participant>`
3. After PRE-COMMIT exists (original or inserted) and all yes-voters have ACK-PRECOMMIT (original or inserted), if **no DECIDE**, insert exactly one:
   - `INS <tx> DECIDE abort`
4. After DECIDE exists (original or inserted), for every participant in the tx's plist that has a `VOTE yes` or `VOTE no` record in the valid prefix, if it lacks an ACK, insert:
   - `INS <tx> ACK <decision> <participant>`
   (decision is commit/abort from DECIDE)
5. If the tx has `c0 BEGIN` and `c0 PREPARE ...` but `c0 END` is missing, insert:
   - `INS <tx> END`
   (END should be inserted for any transaction that has begun, regardless of whether DECIDE exists)

Do **not** insert ACK-PRECOMMIT for participants that never voted or voted no.
Do **not** insert PRE-COMMIT if any participant voted no.

---

## Output
Print:
1. All BAD lines first, sorted by `<tx>` lexicographically:

BAD <tx> <reason>

2. Then all INS lines, sorted canonically:
- tx lexicographic
- op order: PRE-COMMIT < ACK-PRECOMMIT < DECIDE < ACK < END
- for ACK-PRECOMMIT/ACK: participant lexicographic
- for DECIDE/END: no extra key
- decision arg order: abort < commit

If there are no BAD and no INS, output exactly:

OK

Your implementation must be in:
- `/app/solution.py` containing `solve(lines: list[str]) -> str`

The harness will call `solve()` with the raw input lines.
