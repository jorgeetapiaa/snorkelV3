"""
Robust tests for Java gemstone trade analyzer pipeline with nearest-time correlation
and sliding windows.
"""

from pathlib import Path
import subprocess
import json
import random
from collections import defaultdict, Counter
import pytest


APP_PATH = Path("/app")
REPO_PATH = APP_PATH / "repo"
JAVA_SOURCE = REPO_PATH / "analytics/gemstone_trade_analyzer.java"
OUTPUT_CLASS = "gemstone_trade_analyzer"

TRADERS = ["t1", "t2", "t3"]
GEMS = ["Ruby", "Emerald", "Onyx", "Sapphire"]
NUM_RECORDS = 60

WINDOW_STEP = 60
MAX_DIFF = 600


def generate_trades(n=NUM_RECORDS):
    notes_pool = [
        "Red Fire Shine",
        "Green Magic Glow",
        "Dark Shadow Stone",
        "Blue Ocean Calm",
        "Red Magic Clash"
    ]
    return [
        {
            "trader_id": random.choice(TRADERS),
            "timestamp": random.randint(1_700_000_000, 1_700_010_000),
            "gemstone_type": random.choice(GEMS),
            "gems_traded": random.randint(1, 5),
            "market_notes": random.choice(notes_pool),
        }
        for _ in range(n)
    ]


def generate_gem_updates(n=NUM_RECORDS // 2):
    tags_pool = [
        ["Fire", "Red"],
        ["Magic", "Green"],
        ["Shadow", "Dark"],
        ["Ocean", "Blue"]
    ]
    return [
        {
            "gemstone_type": random.choice(GEMS),
            "timestamp": random.randint(1_700_000_000, 1_700_010_000),
            "rarity_tags": random.choice(tags_pool),
            "market_value": random.randint(1, 10),
        }
        for _ in range(n)
    ]


def write_ndjson(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")


def read_ndjson(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def compile_java():
    subprocess.run(["javac", str(JAVA_SOURCE)], check=True)


def run_java(trade_file, gem_file, output_file):
    subprocess.run(
        [
            "java",
            "-cp",
            str(REPO_PATH / "analytics"),
            OUTPUT_CLASS,
            str(trade_file),
            str(gem_file),
            str(output_file),
        ],
        check=True,
    )


def compute_expected(trades, gems):
    gem_map = defaultdict(list)
    for g in gems:
        gem_map[g["gemstone_type"]].append(g)

    filtered = []

    for tr in trades:
        matched_tags = []
        values = []

        events = gem_map.get(tr["gemstone_type"], [])
        if not events:
            continue

        nearest = min(events, key=lambda e: abs(e["timestamp"] - tr["timestamp"]))
        if abs(nearest["timestamp"] - tr["timestamp"]) > MAX_DIFF:
            continue

        for t in nearest["rarity_tags"]:
            if t in tr["market_notes"]:
                matched_tags.append(t)
        if not matched_tags:
            continue

        values.append(nearest["market_value"])

        tr["_matched_tags"] = matched_tags
        tr["_value"] = sum(values) / len(values)
        filtered.append(tr)

    grouped = defaultdict(list)
    for tr in filtered:
        base = (tr["timestamp"] // WINDOW_STEP) * WINDOW_STEP
        windows = [base - 300, base - 240, base - 180, base - 120, base - 60, base]
        for w in windows:
            if w < 0:
                continue
            grouped[(tr["trader_id"], w)].append(tr)

    results = []
    for (trader, window), items in grouped.items():
        count = len(items)
        all_tags = []
        values = []
        for it in items:
            all_tags.extend(it["_matched_tags"])
            values.append(it["_value"])

        unique_tags = len(set(all_tags))

        freq = Counter(all_tags)
        most = None
        if freq:
            max_count = max(freq.values())
            candidates = [k for k, v in freq.items() if v == max_count]
            for it in items:
                for t in it["_matched_tags"]:
                    if t in candidates:
                        most = t
                        break
                if most:
                    break

        avg_value = sum(values) / count if count else 0
        market_score = round(count * avg_value, 2)

        if count >= 50 or market_score >= 120:
            status = "TRENDING"
        elif count >= 30 or market_score >= 80:
            status = "HOT"
        elif count >= 15:
            status = "WARM"
        else:
            status = "COOL"

        results.append({
            "trader_id": trader,
            "window_start": window,
            "trade_count": count,
            "unique_tags": unique_tags,
            "most_common_tag": most,
            "market_score": market_score,
            "trend_status": status,
        })

    results.sort(key=lambda r: (r["trader_id"], r["window_start"]))
    return results


@pytest.fixture
def run_pipeline(tmp_path):
    random.seed(42)
    trades = generate_trades()
    gems = generate_gem_updates()

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    expected = compute_expected(trades, gems)
    actual = read_ndjson(out_file)

    return actual, expected


def test_output_matches_expected(run_pipeline):
    """Verify that the Java pipeline output matches the expected results computed in Python."""    
    actual, expected = run_pipeline
    assert sorted(actual, key=lambda r: (r["trader_id"], r["window_start"])) == \
           sorted(expected, key=lambda r: (r["trader_id"], r["window_start"]))


def test_output_sorted(run_pipeline):
    """Check that the Java pipeline output is sorted by trader ID and window start time."""
    actual, _ = run_pipeline
    keys = [(r["trader_id"], r["window_start"]) for r in actual]
    assert keys == sorted(keys)


def test_input_order_determinism(tmp_path):
    """Ensure that identical processing conditions produce deterministic outputs with respect to input order."""
    random.seed(43) 
    trades = generate_trades()
    gems = generate_gem_updates()

    random.shuffle(trades)
    random.shuffle(gems)

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    expected = compute_expected(trades, gems)
    actual = read_ndjson(out_file)

    assert sorted(actual, key=lambda r: (r["trader_id"], r["window_start"])) == \
           sorted(expected, key=lambda r: (r["trader_id"], r["window_start"]))


def test_correlation_boundary(tmp_path):
    """Verify that trades are matched only with gem updates within the allowed MAX_DIFF time window."""
    trades = [{"trader_id": "t1", "timestamp": 1000, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Fire"}]

    gems_ok = [{"gemstone_type": "Ruby", "timestamp": 1600, "rarity_tags": ["Fire"], "market_value": 5}]
    gems_bad = [{"gemstone_type": "Ruby", "timestamp": 1601, "rarity_tags": ["Fire"], "market_value": 5}]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)

    compile_java()

    write_ndjson(gem_file, gems_ok)
    run_java(trade_file, gem_file, out_file)
    assert read_ndjson(out_file)

    write_ndjson(gem_file, gems_bad)
    run_java(trade_file, gem_file, out_file)
    assert read_ndjson(out_file) == []


def test_window_assignment(tmp_path):
    """Confirm that a trade is correctly assigned to its current and preceding sliding time windows."""
    trades = [{"trader_id": "t1", "timestamp": 120, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Fire"}]
    gems = [{"gemstone_type": "Ruby", "timestamp": 120, "rarity_tags": ["Fire"], "market_value": 1}]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)
    windows = {r["window_start"] for r in rows}

    expected_windows = {0, 60, 120}
    assert windows == expected_windows, f"Unexpected windows: {windows}"


def test_status_levels(tmp_path):
    """Verify that trade volume triggers correct TRENDING and WARM statuses."""
    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000 + i,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Fire",
        }
        for i in range(60)
    ]
    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["Fire"],
            "market_value": 3,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    actual = read_ndjson(out_file)

    statuses = {r["trend_status"] for r in actual}
    assert "TRENDING" in statuses
    assert "WARM" in statuses

    expected = compute_expected(trades, gems)
    assert sorted(actual, key=lambda r: (r["trader_id"], r["window_start"])) == \
           sorted(expected, key=lambda r: (r["trader_id"], r["window_start"]))


def test_most_common_tag_tie(tmp_path):
    """Tie-breaking must prefer first encountered tag, not alphabetical order."""

    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Zeta Alpha",
        },
        {
            "trader_id": "t1",
            "timestamp": 1001,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Alpha Zeta",
        },
    ]

    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["Zeta", "Alpha"],
            "market_value": 1,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    for r in rows:
        assert r["most_common_tag"] == "Zeta"


def test_malformed_input_lines_are_ignored(tmp_path):
    """Verify malformed lines are skipped and valid data is processed correctly."""
    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    valid_trade = {
        "trader_id": "t1",
        "timestamp": 1000,
        "gemstone_type": "Ruby",
        "gems_traded": 1,
        "market_notes": "Fire",
    }

    valid_gem = {
        "gemstone_type": "Ruby",
        "timestamp": 1000,
        "rarity_tags": ["Fire"],
        "market_value": 2,
    }

    with open(trade_file, "w") as f:
        f.write(json.dumps(valid_trade) + "\n")
        f.write("bad_json\n")

    with open(gem_file, "w") as f:
        f.write(json.dumps(valid_gem) + "\n")
        f.write("broken\n")

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    expected = compute_expected([valid_trade], [valid_gem])

    assert sorted(rows, key=lambda r: (r["trader_id"], r["window_start"])) == \
           sorted(expected, key=lambda r: (r["trader_id"], r["window_start"]))

def test_nearest_timestamp_tie_break(tmp_path):
    """If two gem updates are equally near a trade, the one encountered first in input order should be chosen."""
    trades = [{"trader_id": "t1", "timestamp": 1000, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Fire"}]
    gems = [
        {"gemstone_type": "Ruby", "timestamp": 900, "rarity_tags": ["Fire"], "market_value": 5},
        {"gemstone_type": "Ruby", "timestamp": 1100, "rarity_tags": ["Fire"], "market_value": 10},
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)
    # Should pick the first encountered gem update in input order (900 comes first)
    for r in rows:
        assert r["market_score"] == 5


def test_no_tag_match_results_in_skip(tmp_path):
    """Trades that have no matching tags in the nearest gem update should be skipped entirely."""
    trades = [{"trader_id": "t1", "timestamp": 1000, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "UnknownTag"}]
    gems = [{"gemstone_type": "Ruby", "timestamp": 1000, "rarity_tags": ["Fire"], "market_value": 5}]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)
    assert rows == []


def test_window_edge_case(tmp_path):
    """Trade exactly on the boundary of multiple sliding windows should appear in all applicable windows."""
    trades = [{"trader_id": "t1", "timestamp": 300, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Fire"}]
    gems = [{"gemstone_type": "Ruby", "timestamp": 300, "rarity_tags": ["Fire"], "market_value": 1}]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)
    windows = {r["window_start"] for r in rows}
    # It should be in windows: 0, 60, 120, 180, 240, 300
    assert windows == {0, 60, 120, 180, 240, 300}


def test_multiple_trades_same_timestamp_different_tags(tmp_path):
    """Multiple trades at the same timestamp but with different matching tags should maintain separate tag counts."""
    trades = [
        {"trader_id": "t1", "timestamp": 1000, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Fire"},
        {"trader_id": "t1", "timestamp": 1000, "gemstone_type": "Ruby", "gems_traded": 1, "market_notes": "Magic"},
    ]
    gems = [{"gemstone_type": "Ruby", "timestamp": 1000, "rarity_tags": ["Fire", "Magic"], "market_value": 2}]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)
    most_tags = {r["most_common_tag"] for r in rows}
    assert most_tags == {"Fire"}  # deterministic tie-break picks first tag in input order    

def test_hot_status(tmp_path):
    """Ensure that mid-range trade volume triggers HOT status."""
    # 35 trades → count in [30, 50), below TRENDING threshold
    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000 + i,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Fire",
        }
        for i in range(35)
    ]

    # market_value=2 → market_score = 35 * 2 = 70 (below 80)
    # So HOT must be triggered by trade_count, not score
    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["Fire"],
            "market_value": 2,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    # Ensure HOT is actually produced
    assert any(r["trend_status"] == "HOT" for r in rows)

    # Ensure no invalid statuses sneak in
    assert all(r["trend_status"] in ("TRENDING", "HOT", "WARM", "COOL") for r in rows)

def test_hot_status_via_market_score(tmp_path):
    """Ensure that HOT status can be triggered by market_score >= 80 even when trade_count < 30."""

    # 10 trades → below count threshold
    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000 + i,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Fire",
        }
        for i in range(10)
    ]

    # market_value=9 → market_score = 10 * 9 = 90 (>= 80)
    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["Fire"],
            "market_value": 9,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    # Ensure HOT is triggered
    assert any(r["trend_status"] == "HOT" for r in rows)

    # Ensure HOT is coming from score, not count
    assert all(
        r["trade_count"] < 30
        for r in rows
        if r["trend_status"] == "HOT"
    )    

def test_tag_matching_is_case_sensitive(tmp_path):
    """Tag matching must be case-sensitive; lowercase tag should not
    match an uppercase occurrence in market_notes."""
    
    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Fire Glow",
        }
    ]

    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["fire"],  # lowercase
            "market_value": 5,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    # Should be empty because matching is case-sensitive
    assert rows == []    

def test_cool_status(tmp_path):
    """A single low-volume trade in its window should yield COOL status."""

    trades = [
        {
            "trader_id": "t1",
            "timestamp": 1000,
            "gemstone_type": "Ruby",
            "gems_traded": 1,
            "market_notes": "Fire",
        }
    ]

    gems = [
        {
            "gemstone_type": "Ruby",
            "timestamp": 1000,
            "rarity_tags": ["Fire"],
            "market_value": 1,
        }
    ]

    trade_file = tmp_path / "trade_logs.ndjson"
    gem_file = tmp_path / "gem_value_updates.ndjson"
    out_file = tmp_path / "output.ndjson"

    write_ndjson(trade_file, trades)
    write_ndjson(gem_file, gems)

    compile_java()
    run_java(trade_file, gem_file, out_file)

    rows = read_ndjson(out_file)

    assert rows, "Expected at least one output row"
    assert all(r["trend_status"] == "COOL" for r in rows)    