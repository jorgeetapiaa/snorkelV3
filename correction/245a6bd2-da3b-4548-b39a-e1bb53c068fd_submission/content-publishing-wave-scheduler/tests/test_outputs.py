"""Test suite for content publishing wave scheduler."""

import json
import subprocess
import time
from pathlib import Path

import pytest

# Import scoring model
from model_for_tests import PublishingScorer

# Basic paths
INPUT_DIR = Path("/app/task_file/input_data")
OUTPUT_DIR = Path("/app/task_file/output_data")

# Performance thresholds
THRESHOLDS = {
    "news": {
        "throughput_score": 0.74,
        "reviewer_balance_score": 0.73,
        "freshness_score": 0.68,
        "total_score": 0.72,
    },
    "tech": {
        "throughput_score": 0.78,
        "reviewer_balance_score": 0.73,
        "freshness_score": 0.65,
        "total_score": 0.72,
    },
    "lifestyle": {
        "throughput_score": 0.76,
        "reviewer_balance_score": 0.72,
        "freshness_score": 0.63,
        "total_score": 0.70,
    },
}

# Global constraint
MAX_WINDOWS_GLOBAL = 5


def load_jsonl(filepath: Path) -> list:
    """Load JSONL file."""
    items = []
    with open(filepath) as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def test_output_files_exist():
    """Test that all required output files exist."""
    assert OUTPUT_DIR.exists(), f"Output directory not found: {OUTPUT_DIR}"

    required_files = [
        "schedule_news.jsonl",
        "schedule_tech.jsonl",
        "schedule_lifestyle.jsonl",
    ]

    for filename in required_files:
        filepath = OUTPUT_DIR / filename
        assert filepath.exists(), f"Required output file not found: {filename}"


def test_output_files_valid_json():
    """Test that output files contain valid JSONL."""
    output_files = list(OUTPUT_DIR.glob("*.jsonl"))
    assert len(output_files) > 0, "No output files found"

    for f in output_files:
        with open(f) as fp:
            content = fp.read().strip()
            for i, line in enumerate(content.split("\n")):
                if line.strip():
                    try:
                        json.loads(line)
                    except json.JSONDecodeError as e:
                        pytest.fail(f"Invalid JSON in {f.name} line {i+1}: {e}")


def test_output_not_empty():
    """Test that output files are not empty."""
    output_files = list(OUTPUT_DIR.glob("*.jsonl"))
    for f in output_files:
        size = f.stat().st_size
        assert size > 0, f"Output file {f.name} is empty"


def test_output_schema():
    """Test that output files have correct schema."""
    required_fields = ["article_id", "wave_id", "window_id", "publish_order"]

    channels = [
        ("schedule_news.jsonl", "channel_news.jsonl"),
        ("schedule_tech.jsonl", "channel_tech.jsonl"),
        ("schedule_lifestyle.jsonl", "channel_lifestyle.jsonl"),
    ]

    for schedule_file, input_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)
        article_ids = {art["article_id"] for art in articles}

        for i, entry in enumerate(schedule):
            for field in required_fields:
                assert field in entry, (
                    f"Missing field '{field}' in {schedule_file} entry {i}"
                )

            # Validate article_id references valid input
            assert entry["article_id"] in article_ids, (
                f"Unknown article_id {entry['article_id']} in {schedule_file}"
            )

            # Validate publish_order is positive integer
            assert isinstance(entry["publish_order"], int), (
                f"publish_order must be integer in {schedule_file}"
            )
            assert entry["publish_order"] > 0, (
                f"publish_order must be positive in {schedule_file}"
            )


def test_complete_coverage():
    """Test that all input articles are scheduled exactly once."""
    channels = [
        ("schedule_news.jsonl", "channel_news.jsonl"),
        ("schedule_tech.jsonl", "channel_tech.jsonl"),
        ("schedule_lifestyle.jsonl", "channel_lifestyle.jsonl"),
    ]

    for schedule_file, input_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)

        input_ids = {art["article_id"] for art in articles}
        output_ids = [entry["article_id"] for entry in schedule]

        # Check for missing articles
        missing = input_ids - set(output_ids)
        assert len(missing) == 0, (
            f"Missing articles in {schedule_file}: {sorted(missing)[:5]}"
        )

        # Check for duplicates
        assert len(output_ids) == len(set(output_ids)), (
            f"Duplicate articles in {schedule_file}"
        )

        # Check for extra articles
        extra = set(output_ids) - input_ids
        assert len(extra) == 0, (
            f"Unknown articles in {schedule_file}: {sorted(extra)[:5]}"
        )


def test_unique_publish_orders():
    """Test that publish_order values are unique within each channel."""
    channels = [
        "schedule_news.jsonl",
        "schedule_tech.jsonl",
        "schedule_lifestyle.jsonl",
    ]

    for schedule_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        orders = [entry["publish_order"] for entry in schedule]

        assert len(orders) == len(set(orders)), (
            f"Duplicate publish_order values in {schedule_file}"
        )


def test_reference_ordering():
    """Test that referenced articles are published before referencing articles."""
    channels = [
        ("schedule_news.jsonl", "channel_news.jsonl"),
        ("schedule_tech.jsonl", "channel_tech.jsonl"),
        ("schedule_lifestyle.jsonl", "channel_lifestyle.jsonl"),
    ]

    for schedule_file, input_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)

        art_map = {art["article_id"]: art for art in articles}
        schedule_by_id = {entry["article_id"]: entry for entry in schedule}

        for aid, art in art_map.items():
            if aid not in schedule_by_id:
                continue

            entry = schedule_by_id[aid]
            for ref_id in art.get("referenced_articles", []):
                if ref_id not in schedule_by_id:
                    continue  # Cross-channel reference

                ref_entry = schedule_by_id[ref_id]
                assert ref_entry["publish_order"] < entry["publish_order"], (
                    f"Reference violation in {schedule_file}: "
                    f"{ref_id} (order {ref_entry['publish_order']}) must come before "
                    f"{aid} (order {entry['publish_order']})"
                )


def test_author_group_conflicts():
    """Test that no two articles in same wave share author_group."""
    channels = [
        ("schedule_news.jsonl", "channel_news.jsonl"),
        ("schedule_tech.jsonl", "channel_tech.jsonl"),
        ("schedule_lifestyle.jsonl", "channel_lifestyle.jsonl"),
    ]

    for schedule_file, input_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)

        art_map = {art["article_id"]: art for art in articles}

        # Group by wave
        waves = {}
        for entry in schedule:
            wid = entry["wave_id"]
            if wid not in waves:
                waves[wid] = []
            waves[wid].append(entry["article_id"])

        for wave_id, art_ids in waves.items():
            author_groups = {}
            for aid in art_ids:
                if aid not in art_map:
                    continue
                ag = art_map[aid].get("author_group", "")
                if ag:
                    if ag in author_groups:
                        pytest.fail(
                            f"Author conflict in {schedule_file} wave {wave_id}: "
                            f"articles {author_groups[ag]} and {aid} share "
                            f"author_group {ag}"
                        )
                    author_groups[ag] = aid


def test_wave_size_limit():
    """Test that no wave exceeds maximum size."""
    max_wave_size = 8

    for schedule_file in ["schedule_news.jsonl", "schedule_tech.jsonl", "schedule_lifestyle.jsonl"]:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)

        waves = {}
        for entry in schedule:
            wid = entry["wave_id"]
            if wid not in waves:
                waves[wid] = 0
            waves[wid] += 1

        for wave_id, count in waves.items():
            assert count <= max_wave_size, (
                f"Wave {wave_id} in {schedule_file} has {count} articles, "
                f"exceeds max of {max_wave_size}"
            )


def test_wave_word_limit():
    """Test that no wave exceeds maximum word count."""
    max_words = 15000

    channels = [
        ("schedule_news.jsonl", "channel_news.jsonl"),
        ("schedule_tech.jsonl", "channel_tech.jsonl"),
        ("schedule_lifestyle.jsonl", "channel_lifestyle.jsonl"),
    ]

    for schedule_file, input_file in channels:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)

        art_map = {art["article_id"]: art for art in articles}

        # Calculate words per wave
        wave_words = {}
        for entry in schedule:
            wid = entry["wave_id"]
            aid = entry["article_id"]
            if aid in art_map:
                words = art_map[aid].get("word_count", 0)
                wave_words[wid] = wave_words.get(wid, 0) + words

        for wave_id, total_words in wave_words.items():
            assert total_words <= max_words, (
                f"Wave {wave_id} in {schedule_file} has {total_words} words, "
                f"exceeds max of {max_words}"
            )


def test_wave_window_consistency():
    """Test that all articles in same wave have same window."""
    for schedule_file in ["schedule_news.jsonl", "schedule_tech.jsonl", "schedule_lifestyle.jsonl"]:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)

        wave_windows = {}
        for entry in schedule:
            wid = entry["wave_id"]
            window = entry["window_id"]

            if wid in wave_windows:
                assert wave_windows[wid] == window, (
                    f"Wave {wid} in {schedule_file} spans multiple windows: "
                    f"{wave_windows[wid]} and {window}"
                )
            else:
                wave_windows[wid] = window


def test_global_window_limit():
    """Test that total windows across all channels doesn't exceed limit."""
    all_windows = set()

    for schedule_file in ["schedule_news.jsonl", "schedule_tech.jsonl", "schedule_lifestyle.jsonl"]:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        for entry in schedule:
            all_windows.add(entry["window_id"])

    assert len(all_windows) <= MAX_WINDOWS_GLOBAL, (
        f"Total windows {len(all_windows)} exceeds global max of {MAX_WINDOWS_GLOBAL}"
    )


def test_window_capacity():
    """Test that no window exceeds maximum waves."""
    max_waves_per_window = 14

    # Collect all waves per window across all channels
    window_waves = {}

    for schedule_file in ["schedule_news.jsonl", "schedule_tech.jsonl", "schedule_lifestyle.jsonl"]:
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        for entry in schedule:
            window = entry["window_id"]
            wave = entry["wave_id"]

            if window not in window_waves:
                window_waves[window] = set()
            window_waves[window].add(wave)

    for window_id, waves in window_waves.items():
        assert len(waves) <= max_waves_per_window, (
            f"Window {window_id} has {len(waves)} waves, "
            f"exceeds max of {max_waves_per_window}"
        )


class TestPerformanceThresholds:
    """Test performance thresholds for each channel."""

    def test_news_performance(self):
        """Test news channel meets performance thresholds."""
        self._test_channel_performance("news", "schedule_news.jsonl", "channel_news.jsonl")

    def test_tech_performance(self):
        """Test tech channel meets performance thresholds."""
        self._test_channel_performance("tech", "schedule_tech.jsonl", "channel_tech.jsonl")

    def test_lifestyle_performance(self):
        """Test lifestyle channel meets performance thresholds."""
        self._test_channel_performance("lifestyle", "schedule_lifestyle.jsonl", "channel_lifestyle.jsonl")

    def _test_channel_performance(self, channel: str, schedule_file: str, input_file: str):
        """Helper to test a channel's performance."""
        schedule = load_jsonl(OUTPUT_DIR / schedule_file)
        articles = load_jsonl(INPUT_DIR / input_file)

        art_map = {art["article_id"]: art for art in articles}

        scorer = PublishingScorer()
        result = scorer.score_schedule(art_map, schedule)

        assert result["valid"], (
            f"Invalid schedule for {channel}: {result['constraint_violations'][:3]}"
        )

        thresholds = THRESHOLDS[channel]

        assert result["throughput_score"] >= thresholds["throughput_score"], (
            f"{channel} throughput_score {result['throughput_score']:.4f} "
            f"< threshold {thresholds['throughput_score']}"
        )

        assert result["reviewer_balance_score"] >= thresholds["reviewer_balance_score"], (
            f"{channel} reviewer_balance_score {result['reviewer_balance_score']:.4f} "
            f"< threshold {thresholds['reviewer_balance_score']}"
        )

        assert result["freshness_score"] >= thresholds["freshness_score"], (
            f"{channel} freshness_score {result['freshness_score']:.4f} "
            f"< threshold {thresholds['freshness_score']}"
        )

        assert result["total_score"] >= thresholds["total_score"], (
            f"{channel} total_score {result['total_score']:.4f} "
            f"< threshold {thresholds['total_score']}"
        )


@pytest.mark.run_last
class TestDeterminism:
    """Verify solution produces deterministic output."""

    SOLUTION_SCRIPT = Path("/solution/solve.sh")
    TIME_LIMIT_SECONDS = 120

    def test_deterministic_output(self):
        """Running the solution twice must produce identical outputs."""
        if not self.SOLUTION_SCRIPT.exists():
            pytest.skip("Solution script not found")

        output_dir = Path("/app/task_file/output_data")
        if not output_dir.exists():
            pytest.skip("Output directory not found")

        original_outputs = {}
        for output_file in output_dir.glob("*.jsonl"):
            original_outputs[output_file.name] = output_file.read_text()

        if not original_outputs:
            pytest.skip("No output files to test determinism")

        try:
            for output_file in output_dir.glob("*.jsonl"):
                output_file.unlink()

            result1 = subprocess.run(
                ["bash", str(self.SOLUTION_SCRIPT)],
                cwd="/app",
                capture_output=True,
                timeout=self.TIME_LIMIT_SECONDS,
            )

            if result1.returncode != 0:
                pytest.fail("Solution failed on first run")

            first_run = {}
            for output_file in output_dir.glob("*.jsonl"):
                first_run[output_file.name] = output_file.read_text()

            for output_file in output_dir.glob("*.jsonl"):
                output_file.unlink()

            result2 = subprocess.run(
                ["bash", str(self.SOLUTION_SCRIPT)],
                cwd="/app",
                capture_output=True,
                timeout=self.TIME_LIMIT_SECONDS,
            )

            if result2.returncode != 0:
                pytest.fail("Solution failed on second run")

            second_run = {}
            for output_file in output_dir.glob("*.jsonl"):
                second_run[output_file.name] = output_file.read_text()

            for filename in first_run:
                if first_run[filename] != second_run.get(filename, ""):
                    pytest.fail(f"Non-deterministic output in {filename}")

            print("\nDeterminism verified: both runs produced identical outputs")

        finally:
            for filename, content in original_outputs.items():
                (output_dir / filename).write_text(content)


@pytest.mark.run_last
class TestTimeLimit:
    """Verify solution completes within time limit."""

    SOLUTION_SCRIPT = Path("/solution/solve.sh")
    TIME_LIMIT_SECONDS = 120

    def test_solution_completes_within_time_limit(self):
        """Solution must complete within the allocated time limit."""
        if not self.SOLUTION_SCRIPT.exists():
            pytest.skip("Solution script not found")

        output_dir = Path("/app/task_file/output_data")

        original_outputs = {}
        if output_dir.exists():
            for output_file in output_dir.glob("*.jsonl"):
                original_outputs[output_file.name] = output_file.read_text()

        try:
            if output_dir.exists():
                for f in output_dir.glob("*.jsonl"):
                    f.unlink()

            start_time = time.time()

            try:
                result = subprocess.run(
                    ["bash", str(self.SOLUTION_SCRIPT)],
                    cwd="/app",
                    capture_output=True,
                    timeout=self.TIME_LIMIT_SECONDS,
                )
            except subprocess.TimeoutExpired:
                elapsed = time.time() - start_time
                pytest.fail(
                    f"Solution exceeded time limit: ran for {elapsed:.2f}s "
                    f"(limit: {self.TIME_LIMIT_SECONDS}s)"
                )

            elapsed = time.time() - start_time

            if result.returncode != 0:
                pytest.fail(f"Solution failed (exit code {result.returncode})")

            print(f"\nSolution completed in {elapsed:.2f}s (limit: {self.TIME_LIMIT_SECONDS}s)")

        finally:
            if original_outputs:
                for filename, content in original_outputs.items():
                    (output_dir / filename).write_text(content)
