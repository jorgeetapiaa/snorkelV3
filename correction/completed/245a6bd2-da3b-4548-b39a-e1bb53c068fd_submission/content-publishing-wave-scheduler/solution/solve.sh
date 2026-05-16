#!/bin/bash

# Oracle solution for Content Publishing Wave Scheduler
# Uses dependency-aware batching with author group analysis and word count balancing

cat > /app/task_file/your_solution.py << 'PYTHON_SCRIPT'
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, '/app/task_file/scripts')
from model import PublishingScorer, ScoringParams

# Constants
MAX_WAVE_SIZE = 8
MAX_WAVES_PER_WINDOW = 14
MAX_WINDOWS_GLOBAL = 5
MAX_WORDS_PER_WAVE = 15000


def load_articles(filepath: str) -> list:
    """Load articles from JSONL file."""
    articles = []
    with open(filepath) as f:
        for line in f:
            articles.append(json.loads(line))
    return articles


def save_schedule(schedule: list, filepath: str) -> None:
    """Save schedule to JSONL file, sorted by publish_order."""
    schedule.sort(key=lambda x: x['publish_order'])
    with open(filepath, 'w') as f:
        for entry in schedule:
            f.write(json.dumps(entry) + '\n')


def compute_dependency_levels(articles: list) -> dict:
    """
    Compute dependency levels using reverse topological ordering.
    Referenced articles must be published before referencing articles.

    Level 0 = no references to wait for, Level N = depends on something at level N-1.
    """
    art_map = {art['article_id']: art for art in articles}

    # Build reverse dep map: who must be published before this article
    # If B is in A's referenced_articles, B must be published first
    must_wait_for: dict[str, set[str]] = {art['article_id']: set() for art in articles}
    for art in articles:
        aid = art['article_id']
        for ref in art.get('referenced_articles', []):
            if ref in must_wait_for:
                must_wait_for[aid].add(ref)

    levels = {}
    remaining = set(must_wait_for.keys())

    current_level = 0
    while remaining:
        ready = []
        for aid in remaining:
            deps = must_wait_for[aid]
            # Check if all dependencies are already assigned levels
            if deps.issubset(set(levels.keys())):
                ready.append(aid)

        if not ready:
            # Cycle - take first remaining alphabetically
            ready = [sorted(remaining)[0]]

        for aid in ready:
            levels[aid] = current_level
            remaining.remove(aid)

        current_level += 1

    return levels


def check_author_conflict(art1: dict, art2: dict) -> bool:
    """Check if two articles have conflicting author groups."""
    ag1 = art1.get('author_group', '')
    ag2 = art2.get('author_group', '')
    return ag1 and ag2 and ag1 == ag2


def create_optimized_schedule(articles: list, channel_prefix: str,
                              wave_offset: int, window_id_base: str) -> tuple:
    """
    Create an optimized publishing schedule with aggressive batching.

    Strategy:
    1. Compute dependency levels
    2. Within each level, greedily pack non-conflicting articles
    3. Sort by word count to spread long articles
    4. Use larger waves to improve throughput

    Returns: (schedule_entries, num_waves_created, all_waves)
    """
    art_map = {art['article_id']: art for art in articles}
    levels = compute_dependency_levels(articles)

    # Group articles by level
    level_groups = defaultdict(list)
    for aid, level in levels.items():
        level_groups[level].append(aid)

    # Sort each level: fewer conflicts first, then by word count (spread long articles)
    for level in level_groups:
        # Count how many articles share each author group
        ag_counts: dict[str, int] = defaultdict(int)
        for aid in level_groups[level]:
            ag = art_map[aid].get('author_group', '')
            if ag:
                ag_counts[ag] += 1

        # Sort: unique author groups first, then by word count descending
        level_groups[level].sort(
            key=lambda aid: (
                ag_counts.get(art_map[aid].get('author_group', ''), 0),
                -art_map[aid].get('word_count', 0)
            )
        )

    # Build waves level by level with aggressive packing
    all_waves = []
    wave_counter = wave_offset

    for level in sorted(level_groups.keys()):
        art_ids = level_groups[level]
        level_waves: list[list[str]] = []

        for aid in art_ids:
            art = art_map[aid]
            placed = False

            # Try to add to existing wave (prefer fuller waves for throughput)
            # But also consider word balance and word limits
            art_words = art.get('word_count', 0)
            for wave in sorted(level_waves, key=lambda w: -len(w)):
                if len(wave) >= MAX_WAVE_SIZE:
                    continue

                # Check wave word limit
                wave_words = sum(art_map[waid].get('word_count', 0) for waid in wave)
                if wave_words + art_words > MAX_WORDS_PER_WAVE:
                    continue

                # Check for author group violations
                conflict = False
                for existing_aid in wave:
                    if check_author_conflict(art, art_map[existing_aid]):
                        conflict = True
                        break

                if not conflict:
                    wave.append(aid)
                    placed = True
                    break

            if not placed:
                level_waves.append([aid])

        # Add level waves to all waves
        for wave_arts in level_waves:
            wave_counter += 1
            all_waves.append({
                'wave_id': f"{channel_prefix}_wave_{wave_counter:03d}",
                'articles': wave_arts,
                'level': level
            })

    # Build the schedule (window assignment handled globally later)
    schedule_entries = []
    for wave in all_waves:
        for aid in wave['articles']:
            schedule_entries.append({
                'article_id': aid,
                'wave_id': wave['wave_id'],
                'level': wave['level']
            })

    return schedule_entries, wave_counter - wave_offset, all_waves


def assign_windows_globally(all_channel_waves: dict, max_windows: int) -> dict:
    """
    Assign windows globally across all channels to stay within limit.

    Returns dict mapping wave_id to window_id.
    """
    # Collect all waves
    all_waves = []
    for channel_name, waves in all_channel_waves.items():
        for wave in waves:
            all_waves.append((channel_name, wave))

    # Sort waves by channel then by level for consistent ordering
    all_waves.sort(key=lambda x: (x[0], x[1]['level'], x[1]['wave_id']))

    # Assign to windows
    wave_to_window = {}
    waves_per_window = MAX_WAVES_PER_WINDOW
    window_counter = 0
    current_window_wave_count = 0

    for channel_name, wave in all_waves:
        if current_window_wave_count >= waves_per_window:
            window_counter += 1
            current_window_wave_count = 0

        window_id = f"window_{window_counter:02d}"
        wave_to_window[wave['wave_id']] = window_id
        current_window_wave_count += 1

    return wave_to_window


def finalize_schedules(schedule_entries: list, wave_to_window: dict) -> list:
    """Add window assignments and publish order to schedule entries."""
    # Sort by level, then wave_id for consistent publish order
    schedule_entries.sort(key=lambda x: (x['level'], x['wave_id'], x['article_id']))

    schedule = []
    for idx, entry in enumerate(schedule_entries):
        schedule.append({
            'article_id': entry['article_id'],
            'wave_id': entry['wave_id'],
            'window_id': wave_to_window[entry['wave_id']],
            'publish_order': idx + 1
        })

    return schedule


def main():
    base_input = Path("/app/task_file/input_data")
    base_output = Path("/app/task_file/output_data")
    base_output.mkdir(parents=True, exist_ok=True)

    # Load all articles
    news = load_articles(base_input / "channel_news.jsonl")
    tech = load_articles(base_input / "channel_tech.jsonl")
    lifestyle = load_articles(base_input / "channel_lifestyle.jsonl")

    # Create schedules with unique wave prefixes
    entries_news, num_news, waves_news = create_optimized_schedule(
        news, "n", wave_offset=0, window_id_base="window"
    )
    entries_tech, num_tech, waves_tech = create_optimized_schedule(
        tech, "t", wave_offset=num_news, window_id_base="window"
    )
    entries_lifestyle, num_lifestyle, waves_lifestyle = create_optimized_schedule(
        lifestyle, "l", wave_offset=num_news + num_tech, window_id_base="window"
    )

    total_waves = num_news + num_tech + num_lifestyle
    print(f"Total waves: {total_waves}")
    print(f"  News: {num_news} waves for {len(news)} articles")
    print(f"  Tech: {num_tech} waves for {len(tech)} articles")
    print(f"  Lifestyle: {num_lifestyle} waves for {len(lifestyle)} articles")

    # Assign windows globally
    all_channel_waves = {
        'news': waves_news,
        'tech': waves_tech,
        'lifestyle': waves_lifestyle
    }
    wave_to_window = assign_windows_globally(all_channel_waves, MAX_WINDOWS_GLOBAL)

    # Count windows used
    windows_used = len(set(wave_to_window.values()))
    print(f"Windows used: {windows_used} (max {MAX_WINDOWS_GLOBAL})")

    # Finalize schedules
    schedule_news = finalize_schedules(entries_news, wave_to_window)
    schedule_tech = finalize_schedules(entries_tech, wave_to_window)
    schedule_lifestyle = finalize_schedules(entries_lifestyle, wave_to_window)

    # Save schedules
    save_schedule(schedule_news, base_output / "schedule_news.jsonl")
    save_schedule(schedule_tech, base_output / "schedule_tech.jsonl")
    save_schedule(schedule_lifestyle, base_output / "schedule_lifestyle.jsonl")

    # Evaluate using scorer
    scorer = PublishingScorer()

    news_map = {art['article_id']: art for art in news}
    tech_map = {art['article_id']: art for art in tech}
    lifestyle_map = {art['article_id']: art for art in lifestyle}

    result_news = scorer.score_schedule(news_map, schedule_news)
    result_tech = scorer.score_schedule(tech_map, schedule_tech)
    result_lifestyle = scorer.score_schedule(lifestyle_map, schedule_lifestyle)

    print("\nChannel News scores:")
    print(f"  Valid: {result_news['valid']}")
    if not result_news['valid']:
        for v in result_news['constraint_violations'][:3]:
            print(f"    - {v}")
    print(f"  Throughput: {result_news['throughput_score']:.4f}")
    print(f"  Reviewer Balance: {result_news['reviewer_balance_score']:.4f}")
    print(f"  Freshness: {result_news['freshness_score']:.4f}")
    print(f"  Total: {result_news['total_score']:.4f}")

    print("\nChannel Tech scores:")
    print(f"  Valid: {result_tech['valid']}")
    if not result_tech['valid']:
        for v in result_tech['constraint_violations'][:3]:
            print(f"    - {v}")
    print(f"  Throughput: {result_tech['throughput_score']:.4f}")
    print(f"  Reviewer Balance: {result_tech['reviewer_balance_score']:.4f}")
    print(f"  Freshness: {result_tech['freshness_score']:.4f}")
    print(f"  Total: {result_tech['total_score']:.4f}")

    print("\nChannel Lifestyle scores:")
    print(f"  Valid: {result_lifestyle['valid']}")
    if not result_lifestyle['valid']:
        for v in result_lifestyle['constraint_violations'][:3]:
            print(f"    - {v}")
    print(f"  Throughput: {result_lifestyle['throughput_score']:.4f}")
    print(f"  Reviewer Balance: {result_lifestyle['reviewer_balance_score']:.4f}")
    print(f"  Freshness: {result_lifestyle['freshness_score']:.4f}")
    print(f"  Total: {result_lifestyle['total_score']:.4f}")

    print(f"\nSchedules saved to {base_output}/")


if __name__ == "__main__":
    main()
PYTHON_SCRIPT

python3 /app/task_file/your_solution.py
