#!/bin/bash

set -euo pipefail

cat > /app/solution.py <<'PY'
from __future__ import annotations


def solve(lines: list[str]) -> str:
    def cutoff_parse(raw: list[str]):
        out = []
        for ln in raw:
            if not ln.strip() or ln.lstrip().startswith("#"):
                continue
            parts = ln.split()
            if len(parts) < 4 or len(parts) > 5:
                break
            lsn, node, tx, op = parts[:4]
            arg = parts[4] if len(parts) == 5 else None
            try:
                int(lsn)
            except Exception:
                break
            # arg presence rules
            if op in {"BEGIN", "END", "PRE-COMMIT"} and arg is not None:
                break
            if op in {"PREPARE", "VOTE", "DECIDE", "ACK"} and arg is None:
                break
            if op == "ACK-PRECOMMIT" and arg is not None:
                break
            out.append((node, tx, op, arg))
        return out

    recs = cutoff_parse(lines)

    # Collect by tx in file order
    bytx: dict[str, list[tuple[str, str, str | None]]] = {}
    for node, tx, op, arg in recs:
        bytx.setdefault(tx, []).append((node, op, arg))

    bad: dict[str, str] = {}
    # (tx, op, arg, participant)
    ins: list[tuple[str, str, str | None, str | None]] = []

    for tx in sorted(bytx):
        events = bytx[tx]

        seen_begin = False
        prepare_plist: list[str] | None = None
        votes: dict[str, str] = {}
        ack_precommits: dict[str, bool] = {}
        acks: dict[str, str] = {}
        precommit: bool = False
        decide: str | None = None
        seen_end = False

        # Exact duplicate allowance
        seen_exact: set[tuple[str, str, str | None]] = set()

        def mark_bad(reason: str) -> None:
            bad[tx] = reason

        for node, op, arg in events:
            key = (node, op, arg)
            if key in seen_exact:
                # exact duplicate allowed
                continue
            seen_exact.add(key)

            is_coord = node == "c0"
            is_part = node.startswith("p")

            if not seen_begin:
                if not (is_coord and op == "BEGIN"):
                    mark_bad("BAD_MISSING_BEGIN")
                    break

            # role checks
            if is_coord and op in {"VOTE", "ACK", "ACK-PRECOMMIT"}:
                mark_bad("BAD_ROLE")
                break
            if is_part and op in {"BEGIN", "PREPARE", "PRE-COMMIT", "DECIDE", "END"}:
                mark_bad("BAD_ROLE")
                break
            if not (is_coord or is_part):
                mark_bad("BAD_ROLE")
                break

            if is_coord and op == "BEGIN":
                if seen_begin:
                    # non-exact duplicate BEGIN
                    mark_bad("BAD_CONFLICT")
                    break
                seen_begin = True

            elif is_coord and op == "PREPARE":
                if prepare_plist is not None:
                    if arg != ",".join(prepare_plist):
                        mark_bad("BAD_ORDER")
                        break
                    continue
                if not seen_begin:
                    mark_bad("BAD_MISSING_BEGIN")
                    break
                plist = arg.split(",") if arg else []
                if not plist or any(not p.startswith("p") for p in plist):
                    mark_bad("BAD_ORDER")
                    break
                if len(set(plist)) != len(plist):
                    mark_bad("BAD_ORDER")
                    break
                prepare_plist = plist

            elif op == "VOTE":
                if prepare_plist is None:
                    mark_bad("BAD_ORDER")
                    break
                if node not in prepare_plist:
                    mark_bad("BAD_ORDER")
                    break
                if arg not in {"yes", "no"}:
                    mark_bad("BAD_ORDER")
                    break
                if node in votes and votes[node] != arg:
                    mark_bad("BAD_CONFLICT")
                    break
                votes.setdefault(node, arg)

            elif is_coord and op == "PRE-COMMIT":
                if prepare_plist is None:
                    mark_bad("BAD_ORDER")
                    break
                if precommit:
                    mark_bad("BAD_CONFLICT")
                    break
                # Check for NO votes first (takes precedence)
                if any(votes.get(p) == "no" for p in prepare_plist):
                    mark_bad("BAD_ORDER")
                    break
                # Protocol check: all must have voted yes (some may not have voted yet)
                if any(votes.get(p) != "yes" for p in prepare_plist):
                    mark_bad("BAD_PROTOCOL")
                    break
                precommit = True

            elif op == "ACK-PRECOMMIT":
                if prepare_plist is None:
                    mark_bad("BAD_ORDER")
                    break
                if not precommit:
                    mark_bad("BAD_ORDER")
                    break
                if node not in prepare_plist:
                    mark_bad("BAD_ORDER")
                    break
                if node in ack_precommits:
                    mark_bad("BAD_CONFLICT")
                    break
                # Only yes voters can ACK-PRECOMMIT
                if votes.get(node) != "yes":
                    mark_bad("BAD_ORDER")
                    break
                ack_precommits[node] = True

            elif is_coord and op == "DECIDE":
                if prepare_plist is None:
                    mark_bad("BAD_ORDER")
                    break
                if not precommit:
                    mark_bad("BAD_ORDER")
                    break
                if arg not in {"commit", "abort"}:
                    mark_bad("BAD_ORDER")
                    break
                if decide is not None and decide != arg:
                    mark_bad("BAD_CONFLICT")
                    break
                # Protocol check at decision time
                if arg == "commit":
                    # All must have voted yes AND ACK-PRECOMMIT
                    if any(votes.get(p) != "yes" for p in prepare_plist):
                        mark_bad("BAD_PROTOCOL")
                        break
                    if any(p not in ack_precommits for p in prepare_plist):
                        mark_bad("BAD_PROTOCOL")
                        break
                decide = arg

            elif op == "ACK":
                if prepare_plist is None:
                    mark_bad("BAD_ORDER")
                    break
                if decide is None:
                    mark_bad("BAD_ORDER")
                    break
                if node not in prepare_plist:
                    mark_bad("BAD_ORDER")
                    break
                if arg not in {"commit", "abort"}:
                    mark_bad("BAD_ORDER")
                    break
                if arg != decide:
                    mark_bad("BAD_ORDER")
                    break
                if node in acks and acks[node] != arg:
                    mark_bad("BAD_CONFLICT")
                    break
                acks.setdefault(node, arg)

            elif is_coord and op == "END":
                if decide is None:
                    mark_bad("BAD_ORDER")
                    break
                if seen_end:
                    mark_bad("BAD_CONFLICT")
                    break
                seen_end = True

            else:
                mark_bad("BAD_ORDER")
                break

        if tx in bad:
            continue

        # Only repair if we have a participant set
        if seen_begin and prepare_plist is not None:
            # Check if all voted yes (for PRE-COMMIT eligibility)
            # all_yes is True only if all participants have voted and all voted yes
            all_yes = all(votes.get(p) == "yes" for p in prepare_plist)
            any_no = any(votes.get(p) == "no" for p in prepare_plist)
            
            # Insert PRE-COMMIT if missing and all yes (and no no votes)
            if all_yes and not any_no and not precommit:
                ins.append((tx, "PRE-COMMIT", None, None))
                precommit = True
            
            # Insert ACK-PRECOMMIT for yes voters after PRE-COMMIT
            if precommit:
                for p in prepare_plist:
                    if votes.get(p) == "yes" and p not in ack_precommits:
                        ins.append((tx, "ACK-PRECOMMIT", None, p))
                        ack_precommits[p] = True
            
            # Insert DECIDE abort if missing (after PRE-COMMIT exists)
            if precommit and decide is None:
                ins.append((tx, "DECIDE", "abort", None))
                decide = "abort"
            
            # ACK only for voters (only if DECIDE exists)
            if decide is not None:
                for p in votes:
                    if p not in acks:
                        ins.append((tx, "ACK", decide, p))
            
            # Insert END if missing (regardless of DECIDE, as long as we have PREPARE)
            if not seen_end:
                ins.append((tx, "END", None, None))

    # Build output
    out: list[str] = []
    for tx in sorted(bad):
        out.append(f"BAD {tx} {bad[tx]}")

    op_order = {"PRE-COMMIT": 0, "ACK-PRECOMMIT": 1, "DECIDE": 2, "ACK": 3, "END": 4}
    dec_order = {"abort": 0, "commit": 1}

    ins_sorted = sorted(
        ins,
        key=lambda t: (
            t[0],
            op_order.get(t[1], 99),
            (t[3] or ""),
            (dec_order.get(t[2], 0) if t[2] is not None else 0),
        ),
    )

    for tx, op, arg, part in ins_sorted:
        if op == "PRE-COMMIT":
            out.append(f"INS {tx} PRE-COMMIT")
        elif op == "ACK-PRECOMMIT":
            out.append(f"INS {tx} ACK-PRECOMMIT {part}")
        elif op == "DECIDE":
            out.append(f"INS {tx} DECIDE {arg}")
        elif op == "ACK":
            out.append(f"INS {tx} ACK {arg} {part}")
        else:
            out.append(f"INS {tx} END")

    return "OK" if not out else "\n".join(out)
PY
