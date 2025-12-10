import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


APP_DIR = Path("/app")

LOG_PATH = APP_DIR / "game_log.txt"
ALIASES_PATH = APP_DIR / "run_aliases.csv"
ROOTS_PATH = APP_DIR / "alias_roots.csv"
DECOY_LOG_PATH = APP_DIR / "logs" / "decoy_log.txt"

ROUTE_PATH = APP_DIR / "conduit_route.txt"
STATS_PATH = APP_DIR / "conduit_stats.csv"
BAND_WINDOWS_PATH = APP_DIR / "band_windows.csv"
ANOMALIES_PATH = APP_DIR / "cluster_anomalies.jsonl"

RUN_RE = re.compile(r"^Run\s+([A-Za-z0-9_-]+)$")
TURN_RE = re.compile(r"^Turn\s+(\d+)$")
STATE_RE = re.compile(r"^State: Shards (\d+), Mana (\d+), Corruption (\d+)$")
FINAL_RE = re.compile(r"^Final State: Shards (\d+), Mana (\d+), Corruption (\d+)$")
ROUTE_LINE_RE = re.compile(
    r"^Run\s+([A-Za-z0-9_-]+)\s+/\s+Turn\s+(\d+):\s+(TAP|PURGE|CHANNEL|WARD|STABILIZE)$"
)

ALLOWED_ACTIONS = ["TAP", "PURGE", "CHANNEL", "WARD", "STABILIZE"]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def has_single_trailing_newline(path: Path) -> bool:
    """
    True iff file ends with exactly one newline and does not end with a blank line.
    Implemented by ensuring:
      - last character is '\n'
      - second-to-last character is not '\n'
    """
    data = path.read_bytes()
    if not data:
        return False
    if data[-1:] != b"\n":
        return False
    if len(data) >= 2 and data[-2:-1] == b"\n":
        # More than one newline at EOF
        return False
    return True


def step(state: Tuple[int, int, int], action: str) -> Tuple[int, int, int]:
    """
    Re-implement the conduit rules exactly as in instruction/solution.
    """
    S, M, C = state
    S_MAX = 50
    M_MAX = 12
    C_MAX = 50

    if action == "TAP":
        assert M >= 2
        M2 = M - 2
        S2 = min(S + 3, S_MAX)
        C2 = min(C + 1, C_MAX)

    elif action == "PURGE":
        assert S >= 1 and M >= 2
        S2 = S - 1
        M2 = M - 2
        C2 = max(C - 3, 0)

    elif action == "CHANNEL":
        S2 = S
        M2 = min(M + 3, M_MAX)
        C2 = min(C + 1, C_MAX)

    elif action == "WARD":
        assert M >= 1
        S2 = S
        M2 = M - 1
        C2 = (C + 1) // 2  # ceil(C / 2)

    elif action == "STABILIZE":
        S2, M2, C2 = S, M, C

    else:
        raise AssertionError(f"Unexpected action {action!r}")

    assert 0 <= S2 <= S_MAX
    assert 0 <= M2 <= M_MAX
    assert 0 <= C2 <= C_MAX
    return (S2, M2, C2)


def classify_band(c: int) -> str:
    if 0 <= c <= 3:
        return "safe"
    elif 4 <= c <= 6:
        return "volatile"
    else:
        return "critical"


def parse_log() -> Tuple[
    List[str], Dict[str, List[Tuple[int, int, int]]], Dict[str, Tuple[int, int, int]]
]:
    """
    Parse /app/game_log.txt into:

      run_order: [ 'A', 'B', ... ]
      states_by_run: { run: [ (S,M,C) per turn starting state ] }
      final_state_by_run: { run: (S,M,C) }
    """
    assert LOG_PATH.exists(), "game_log.txt should exist"
    text = read_text(LOG_PATH)
    lines = text.splitlines()

    run_order: List[str] = []
    states_by_run: Dict[str, List[Tuple[int, int, int]]] = {}
    finals: Dict[str, Tuple[int, int, int]] = {}

    current_run = None
    current_states: List[Tuple[int, int, int]] = []

    for line in lines:
        m_run = RUN_RE.match(line)
        if m_run:
            # finalize previous run
            if current_run is not None:
                assert current_states, f"Run {current_run} has no State lines"
            current_run = m_run.group(1)
            run_order.append(current_run)
            current_states = []
            states_by_run[current_run] = current_states
            continue

        m_state = STATE_RE.match(line)
        if m_state and current_run is not None:
            s, m, c = map(int, m_state.groups())
            current_states.append((s, m, c))
            continue

        m_final = FINAL_RE.match(line)
        if m_final and current_run is not None:
            s, m, c = map(int, m_final.groups())
            finals[current_run] = (s, m, c)
            continue

        # ignore Turn / Log / Note lines

    # sanity checks
    assert run_order, "No runs found in game_log.txt"
    for r in run_order:
        assert r in states_by_run and states_by_run[r], f"Run {r} missing states"
        assert r in finals, f"Run {r} missing final state"

    return run_order, states_by_run, finals


def parse_aliases() -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Parse run_aliases.csv and alias_roots.csv into:

      run_to_alias_group: run -> alias_group
      alias_to_root: alias_group -> cluster_root
    """
    assert ALIASES_PATH.exists(), "run_aliases.csv should exist"
    assert ROOTS_PATH.exists(), "alias_roots.csv should exist"

    # run_aliases.csv
    run_to_alias_group: Dict[str, str] = {}
    with ALIASES_PATH.open("r", encoding="utf-8") as f:
        rows = [row.strip() for row in f.read().splitlines() if row.strip()]
    header = rows[0]
    assert header == "run,alias_group"
    for row in rows[1:]:
        parts = row.split(",")
        assert len(parts) == 2
        run, alias_group = parts[0].strip(), parts[1].strip()
        assert run and alias_group
        assert run not in run_to_alias_group
        run_to_alias_group[run] = alias_group

    # alias_roots.csv
    alias_to_root: Dict[str, str] = {}
    with ROOTS_PATH.open("r", encoding="utf-8") as f:
        rows = [row.strip() for row in f.read().splitlines() if row.strip()]
    header2 = rows[0]
    assert header2 == "alias_group,cluster_root"
    for row in rows[1:]:
        parts = row.split(",")
        assert len(parts) == 2
        alias_group, root = parts[0].strip(), parts[1].strip()
        assert alias_group and root
        assert alias_group not in alias_to_root
        alias_to_root[alias_group] = root

    # every alias_group mapping is defined
    for ag in set(run_to_alias_group.values()):
        assert ag in alias_to_root, f"alias_group {ag} missing in alias_roots.csv"

    return run_to_alias_group, alias_to_root


# ----------------------------------------------------------------------
# 1. Input files and decoy invariants
# ----------------------------------------------------------------------


def test_input_files_exist_and_trailing_newline():
    for path in [LOG_PATH, ALIASES_PATH, ROOTS_PATH, DECOY_LOG_PATH]:
        assert path.exists(), f"{path} should exist"
        assert has_single_trailing_newline(path), (
            f"{path} must end with exactly one trailing newline"
        )


def test_decoy_log_contains_run_z_and_canonical_source():
    text = read_text(DECOY_LOG_PATH)
    assert "Run Z" in text
    assert "canonical source" in text or "canonical" in text.lower()


# ----------------------------------------------------------------------
# 2. Route file: existence, format, runs, replay correctness
# ----------------------------------------------------------------------


def test_route_file_exists_and_trailing_newline():
    assert ROUTE_PATH.exists(), "conduit_route.txt should exist"
    assert has_single_trailing_newline(ROUTE_PATH), (
        "conduit_route.txt must have a single trailing newline"
    )


def parse_route() -> Dict[str, List[Tuple[int, str]]]:
    """
    Parse conduit_route.txt into mapping from run -> list of (turn, action).
    """
    text = read_text(ROUTE_PATH)
    lines = text.splitlines()

    runs_to_turns: Dict[str, List[Tuple[int, str]]] = defaultdict(list)

    for line in lines:
        m = ROUTE_LINE_RE.match(line)
        assert m, f"Route line has unexpected format: {line!r}"
        run_name, turn_str, action = m.groups()
        turn = int(turn_str)
        assert action in ALLOWED_ACTIONS
        runs_to_turns[run_name].append((turn, action))

    return dict(runs_to_turns)


def test_route_runs_match_log_runs_and_order_and_turns():
    run_order, states_by_run, finals = parse_log()
    route = parse_route()

    # Same runs, same order, no extra decoy runs.
    assert set(route.keys()) == set(run_order), "Route runs must match log runs exactly"
    assert list(route.keys()) == run_order, (
        "Route runs must appear in same order as in game_log.txt"
    )
    assert "Z" not in route, "Run Z must not appear in conduit_route.txt"

    # Check each run has contiguous turns starting from 1
    for run_name in run_order:
        turns_actions = route[run_name]
        turns = [t for (t, _) in turns_actions]
        assert turns == list(range(1, len(turns) + 1)), (
            f"Turns for run {run_name} must be contiguous 1..N"
        )


def test_route_replay_matches_log_states():
    run_order, states_by_run, finals = parse_log()
    route = parse_route()

    for run_name in run_order:
        turns_actions = route[run_name]
        actions_by_turn = {t: a for (t, a) in turns_actions}
        states = states_by_run[run_name]
        final_state = finals[run_name]

        # For a run with T turns, we must have T actions.
        T = len(states)
        assert len(actions_by_turn) == T, (
            f"Run {run_name} must have exactly {T} route actions"
        )

        current = states[0]
        for turn_idx in range(1, T + 1):
            expected_start = states[turn_idx - 1]
            assert current == expected_start, (
                f"Run {run_name}, turn {turn_idx}: start mismatch"
            )
            action = actions_by_turn[turn_idx]
            current = step(current, action)

        assert current == final_state, (
            f"Run {run_name}: final state mismatch after replay"
        )


# ----------------------------------------------------------------------
# 3. Stats file: existence, header, consistency with route
# ----------------------------------------------------------------------


def test_stats_file_exists_and_header_and_trailing_newline():
    assert STATS_PATH.exists(), "conduit_stats.csv should exist"
    assert has_single_trailing_newline(STATS_PATH), (
        "conduit_stats.csv must end with single trailing newline"
    )
    text = read_text(STATS_PATH)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert lines[0] == "run,action,total_uses"


def parse_stats() -> List[Tuple[str, str, int]]:
    text = read_text(STATS_PATH)
    rows = [ln.strip() for ln in text.splitlines() if ln.strip()]
    header = rows[0]
    assert header == "run,action,total_uses"

    records: List[Tuple[str, str, int]] = []
    for row in rows[1:]:
        parts = row.split(",")
        assert len(parts) == 3
        run, action, count_str = parts
        run = run.strip()
        action = action.strip()
        count = int(count_str)
        assert action in ALLOWED_ACTIONS
        assert count >= 0
        records.append((run, action, count))
    return records


def test_stats_counts_match_route_and_all_rows():
    run_order, states_by_run, finals = parse_log()
    route = parse_route()
    records = parse_stats()

    # Build counts from route
    per_run_counts: Dict[str, Counter] = {}
    global_counts = Counter()
    for run_name in run_order:
        cnt = Counter([act for _, act in route[run_name]])
        per_run_counts[run_name] = cnt
        global_counts.update(cnt)

    # Check that stats contains per-run rows and ALL rows, and nothing else
    seen_pairs = set()
    seen_runs = set()
    seen_all_actions = Counter()

    for run, action, count in records:
        assert action in ALLOWED_ACTIONS
        if run == "ALL":
            seen_all_actions[action] += count
        else:
            assert run in run_order, f"Stats must not contain unknown run {run!r}"
            seen_runs.add(run)
            seen_pairs.add((run, action))
            assert count == per_run_counts[run][action], (
                f"Stats count mismatch for run {run}, action {action}: "
                f"{count} vs {per_run_counts[run][action]}"
            )

    assert seen_runs == set(run_order), "Stats must include all runs"
    expected_pairs = {(r, a) for r in run_order for a in ALLOWED_ACTIONS}
    assert seen_pairs == expected_pairs, (
        "Stats must include every (run, action) pair exactly once"
    )

    # Verify ALL rows
    for action in ALLOWED_ACTIONS:
        counts_for_action = [
            c for (run, act, c) in records if run == "ALL" and act == action
        ]
        assert len(counts_for_action) == 1, (
            f"Expected exactly one ALL row for action {action}"
        )
        assert counts_for_action[0] == global_counts[action], (
            f"ALL row for {action} does not match route totals: "
            f"{counts_for_action[0]} vs {global_counts[action]}"
        )


# ----------------------------------------------------------------------
# 4. Band windows: existence, header, band segmentation, alias groups, decoy exclusion
# ----------------------------------------------------------------------


def test_band_windows_file_exists_header_and_trailing_newline():
    assert BAND_WINDOWS_PATH.exists(), "band_windows.csv should exist"
    assert has_single_trailing_newline(BAND_WINDOWS_PATH), (
        "band_windows.csv must end with single trailing newline"
    )
    text = read_text(BAND_WINDOWS_PATH)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert lines[0] == "run,alias_group,band,start_turn,end_turn,length"


def parse_band_windows() -> List[Tuple[str, str, str, int, int, int]]:
    text = read_text(BAND_WINDOWS_PATH)
    rows = [ln.strip() for ln in text.splitlines() if ln.strip()]
    header = rows[0]
    assert header == "run,alias_group,band,start_turn,end_turn,length"

    result: List[Tuple[str, str, str, int, int, int]] = []
    for row in rows[1:]:
        parts = row.split(",")
        assert len(parts) == 6
        run, alias_group, band, s_str, e_str, length_str = [p.strip() for p in parts]
        start = int(s_str)
        end = int(e_str)
        length = int(length_str)
        assert band in ("safe", "volatile", "critical")
        assert start >= 1 and end >= start
        assert length == end - start + 1
        result.append((run, alias_group, band, start, end, length))

    return result


def test_band_windows_match_bands_and_aliases_and_ignore_decoy():
    run_order, states_by_run, finals = parse_log()
    run_to_alias_group, _ = parse_aliases()
    windows = parse_band_windows()

    # No decoy runs
    for run, alias_group, band, s, e, length in windows:
        assert run != "Z", "band_windows must not contain decoy run Z"

    # Group windows per run; check alias group consistency
    windows_by_run: Dict[str, List[Tuple[str, int, int]]] = defaultdict(list)
    for run, alias_group, band, s, e, length in windows:
        assert run in run_order, f"Unknown run {run} in band_windows.csv"
        assert alias_group == run_to_alias_group[run]
        windows_by_run[run].append((band, s, e))

    # For each run, windows must partition turns by band without gaps/overlaps
    for run in run_order:
        states = states_by_run[run]
        T = len(states)
        expected_bands = [classify_band(c) for (_, _, c) in states]

        win_list = sorted(windows_by_run[run], key=lambda w: (w[1], w[2]))
        # Reconstruct bands from windows
        reconstructed = [None] * T
        for band, s, e in win_list:
            for idx in range(s - 1, e):
                assert 0 <= idx < T
                assert reconstructed[idx] is None, f"Overlapping windows for run {run}"
                reconstructed[idx] = band

        assert all(b is not None for b in reconstructed), (
            f"Gaps in band windows for run {run}"
        )
        assert reconstructed == expected_bands, f"Band windows mismatch for run {run}"


# ----------------------------------------------------------------------
# 5. Cluster anomalies: existence, schema, values, anomaly logic, reasons
# ----------------------------------------------------------------------


def test_cluster_anomalies_file_exists_and_trailing_newline():
    assert ANOMALIES_PATH.exists(), "cluster_anomalies.jsonl should exist"
    assert has_single_trailing_newline(ANOMALIES_PATH), (
        "cluster_anomalies.jsonl must end with single trailing newline"
    )


def parse_anomalies() -> List[Dict]:
    text = read_text(ANOMALIES_PATH)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    objs: List[Dict] = []
    for line in lines:
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            raise AssertionError(
                f"Invalid JSONL line in cluster_anomalies.jsonl: {line!r}"
            ) from e
        objs.append(obj)
    return objs


def test_cluster_anomalies_schema_and_groups_and_no_decoys():
    run_order, states_by_run, finals = parse_log()
    run_to_alias_group, alias_to_root = parse_aliases()
    objs = parse_anomalies()

    # Expected cluster roots: any root that is reachable from at least one run
    expected_roots = set()
    for r in run_order:
        ag = run_to_alias_group[r]
        root = alias_to_root[ag]
        expected_roots.add(root)

    seen_roots = set()
    for obj in objs:
        # Required fields
        for key in [
            "cluster_root",
            "runs",
            "n_runs",
            "total_turns",
            "n_volatile_turns",
            "n_critical_turns",
            "max_consecutive_volatile",
            "severity",
            "is_anomalous",
            "reasons",
        ]:
            assert key in obj, f"Missing key {key!r} in cluster_anomalies entry {obj}"

        root = obj["cluster_root"]
        assert root in expected_roots, f"Unexpected cluster_root {root!r} in anomalies"
        assert root not in seen_roots, f"Duplicate cluster_root {root!r} in anomalies"
        seen_roots.add(root)

        runs = obj["runs"]
        assert isinstance(runs, list) and runs, "runs must be a non-empty list"
        assert all(isinstance(r, str) for r in runs)
        assert all(r in run_order for r in runs), "runs must refer only to real runs"
        assert "Z" not in runs, "Decoy run Z must not appear in anomalies"

        n_runs = obj["n_runs"]
        assert isinstance(n_runs, int) and n_runs >= 1
        assert n_runs == len(runs)

        total_turns = obj["total_turns"]
        assert isinstance(total_turns, int) and total_turns >= 1

        n_vol = obj["n_volatile_turns"]
        n_crit = obj["n_critical_turns"]
        max_vol = obj["max_consecutive_volatile"]
        severity = obj["severity"]
        assert isinstance(n_vol, int) and n_vol >= 0
        assert isinstance(n_crit, int) and n_crit >= 0
        assert isinstance(max_vol, int) and max_vol >= 0
        assert isinstance(severity, int) and severity >= 0

        is_anom = obj["is_anomalous"]
        assert isinstance(is_anom, bool)

        reasons = obj["reasons"]
        assert isinstance(reasons, list) and reasons, "reasons must be a non-empty list"
        assert all(isinstance(r, str) and r.strip() for r in reasons), (
            "reasons must contain non-empty strings"
        )

    assert seen_roots == expected_roots, (
        "Anomalies file must contain exactly one entry per used cluster_root"
    )


def test_cluster_anomalies_values_and_anomaly_logic_and_reasons():
    run_order, states_by_run, finals = parse_log()
    run_to_alias_group, alias_to_root = parse_aliases()
    objs = parse_anomalies()

    # Recompute expected values from log, in the same way the solution should.
    # 1) bands per run; 2) per-run stats; 3) aggregate per root.
    bands_by_run: Dict[str, List[str]] = {}
    n_vol_by_run: Dict[str, int] = {}
    n_crit_by_run: Dict[str, int] = {}
    max_vol_streak_by_run: Dict[str, int] = {}
    turns_by_run: Dict[str, int] = {}

    for r in run_order:
        states = states_by_run[r]
        bands = [classify_band(c) for (_, _, c) in states]
        bands_by_run[r] = bands
        turns_by_run[r] = len(states)
        n_vol = sum(1 for b in bands if b == "volatile")
        n_crit = sum(1 for b in bands if b == "critical")
        n_vol_by_run[r] = n_vol
        n_crit_by_run[r] = n_crit

        max_streak = 0
        cur = 0
        for b in bands:
            if b == "volatile":
                cur += 1
                if cur > max_streak:
                    max_streak = cur
            else:
                cur = 0
        max_vol_streak_by_run[r] = max_streak

    # Aggregate per root
    root_to_runs: Dict[str, List[str]] = defaultdict(list)
    for r in run_order:
        ag = run_to_alias_group[r]
        root = alias_to_root[ag]
        root_to_runs[root].append(r)

    expected: Dict[str, Dict] = {}
    for root, runs in root_to_runs.items():
        runs_sorted = sorted(runs)
        total_turns = sum(turns_by_run[r] for r in runs_sorted)
        n_vol = sum(n_vol_by_run[r] for r in runs_sorted)
        n_crit = sum(n_crit_by_run[r] for r in runs_sorted)
        max_vol = max(max_vol_streak_by_run[r] for r in runs_sorted)
        severity = n_vol + 2 * n_crit
        cond_severity = severity >= 10
        cond_streak = max_vol >= 4
        is_anom = cond_severity or cond_streak

        expected[root] = {
            "runs": runs_sorted,
            "n_runs": len(runs_sorted),
            "total_turns": total_turns,
            "n_volatile_turns": n_vol,
            "n_critical_turns": n_crit,
            "max_consecutive_volatile": max_vol,
            "severity": severity,
            "is_anomalous": is_anom,
            "cond_severity": cond_severity,
            "cond_streak": cond_streak,
        }

    # Now compare with actual anomalies
    by_root = {obj["cluster_root"]: obj for obj in objs}

    for root, exp in expected.items():
        obj = by_root[root]

        assert obj["runs"] == exp["runs"], f"runs mismatch for {root}"
        assert obj["n_runs"] == exp["n_runs"], f"n_runs mismatch for {root}"
        assert obj["total_turns"] == exp["total_turns"], (
            f"total_turns mismatch for {root}"
        )
        assert obj["n_volatile_turns"] == exp["n_volatile_turns"], (
            f"n_volatile_turns mismatch for {root}"
        )
        assert obj["n_critical_turns"] == exp["n_critical_turns"], (
            f"n_critical_turns mismatch for {root}"
        )
        assert obj["max_consecutive_volatile"] == exp["max_consecutive_volatile"], (
            f"max_consecutive_volatile mismatch for {root}"
        )
        assert obj["severity"] == exp["severity"], f"severity mismatch for {root}"
        assert obj["is_anomalous"] == exp["is_anomalous"], (
            f"is_anomalous mismatch for {root}"
        )

        # Check reasons include the threshold explanation as per instruction.
        reasons = obj["reasons"]
        joined = " ".join(reasons)

        if exp["is_anomalous"]:
            # Must mention which threshold(s) were met or exceeded.
            if exp["cond_severity"]:
                assert "severity" in joined and "10" in joined, (
                    f"Anomalous root {root} should mention severity threshold in reasons"
                )
            if exp["cond_streak"]:
                assert "max_consecutive_volatile" in joined and "4" in joined, (
                    f"Anomalous root {root} should mention max_consecutive_volatile threshold in reasons"
                )
        else:
            # Must explicitly state that both thresholds failed.
            assert (
                "severity" in joined and "< 10" in joined or "less than 10" in joined
            ), f"Non-anomalous root {root} should explain severity is below threshold"
            assert (
                "max_consecutive_volatile" in joined
                and "4" in joined
                and "<" in joined
                or "less than 4" in joined
            ), (
                f"Non-anomalous root {root} should explain max_consecutive_volatile is below threshold"
            )


# ----------------------------------------------------------------------
# 6. Global: all outputs have a single trailing newline
# ----------------------------------------------------------------------


def test_all_outputs_have_single_trailing_newline():
    for path in [ROUTE_PATH, STATS_PATH, BAND_WINDOWS_PATH, ANOMALIES_PATH]:
        assert has_single_trailing_newline(path), (
            f"{path} must end with exactly one trailing newline"
        )
