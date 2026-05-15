# Content Publishing Pipeline Wave Scheduler

## Background

You are building a publishing scheduler for a multi-channel content platform. The system must coordinate article publications that have reference dependencies and authorship constraints. Articles that cite or link to other articles cannot be published until those referenced articles are live. Additionally, articles by the same author cannot be published simultaneously due to editorial review bottlenecks. Your goal is to minimize total publishing time while ensuring correctness, balancing reviewer workload, and maximizing content freshness.

## Goal

Read input from:
- `/app/task_file/input_data/channel_news.jsonl`
- `/app/task_file/input_data/channel_tech.jsonl`
- `/app/task_file/input_data/channel_lifestyle.jsonl`

Write output to:
- `/app/task_file/output_data/schedule_news.jsonl`
- `/app/task_file/output_data/schedule_tech.jsonl`
- `/app/task_file/output_data/schedule_lifestyle.jsonl`

## Problem Description

The publishing system receives article manifests from multiple content channels. Each article has:
- **article_id**: Unique identifier for the article
- **channel**: The content channel this article belongs to (e.g., news, tech, lifestyle)
- **referenced_articles**: List of article_ids that this article links to or cites (these must be published first)
- **word_count**: Article length in words (affects review time and publishing load)
- **author_id**: Identifier for the article's author
- **editorial_complexity**: Complexity score (1-100) indicating review difficulty
- **author_group**: Identifier for authors who share a review queue and cannot publish together

Articles must be assigned to waves, where each wave executes within a publishing window. Articles in the same wave are published concurrently, so they must not have authorship conflicts.

## Input Data

Three content channel files are provided:
- `/app/task_file/input_data/channel_news.jsonl` (95 articles)
- `/app/task_file/input_data/channel_tech.jsonl` (80 articles)
- `/app/task_file/input_data/channel_lifestyle.jsonl` (70 articles)

Each line contains a JSON object:
```json
{
  "article_id": "art_00001",
  "channel": "news",
  "referenced_articles": ["art_00005", "art_00012"],
  "word_count": 1250,
  "author_id": "author_042",
  "editorial_complexity": 35,
  "author_group": "ag_003"
}
```

**Field Descriptions:**
- `article_id` (string): Unique identifier, format "art_NNNNN"
- `channel` (string): One of "news", "tech", or "lifestyle"
- `referenced_articles` (list of strings): Article IDs that this article references (may be empty, **may include articles from other channels**). Note: Cross-channel references (references to articles in different channels) are **not validated** - only references to articles within the same channel are enforced.
- `word_count` (integer): Article length, range 500-5000 words
- `author_id` (string): Author identifier, format "author_NNN"
- `editorial_complexity` (integer): Complexity score 1-100, higher means harder to review
- `author_group` (string): Author group identifier, format "ag_NNN" (articles with same group cannot be in same wave)

**Important**: Do not modify the input files. Input integrity is verified during testing.

## Scoring Model

A complete scoring model implementation is provided at `/app/task_file/scripts/model.py`. Reading this file is essential to understand how your solution will be evaluated.

The model (`PublishingScorer` class) provides:
- `score_schedule(articles, schedule)`: Calculate all metrics for a publishing schedule

The scoring model evaluates:
- **Throughput Score**: How well articles are parallelized within waves and how efficiently windows are utilized
- **Reviewer Balance Score**: How evenly high-complexity articles are distributed and how reviewer load is balanced
- **Freshness Score**: How well the schedule supports timely publishing and maintains reference locality

The exact scoring formulas and weights are implemented in the code. You must analyze this file to understand the optimization objectives.

## Output Format

For each input channel, produce a corresponding publishing schedule file in `/app/task_file/output_data/`:
- `schedule_news.jsonl` (for channel_news.jsonl)
- `schedule_tech.jsonl` (for channel_tech.jsonl)
- `schedule_lifestyle.jsonl` (for channel_lifestyle.jsonl)

Each output line must contain:
```json
{
  "article_id": "art_00001",
  "wave_id": "wave_003",
  "window_id": "window_02",
  "publish_order": 3
}
```

**Field Descriptions:**
- `article_id` (string): Must match an input article_id exactly
- `wave_id` (string): Identifier for the concurrent publishing wave (any unique string, e.g., "wave_001", "news_w1"). Wave IDs are scoped per-channel - the same wave_id in different channel files represents different waves.
- `window_id` (string): Publishing window assignment, format "window_NN" (e.g., "window_00", "window_01")
- `publish_order` (integer): Global ordering position (1-indexed, unique per channel)

**Output must be sorted by `publish_order` ascending within each file.**

## Hard Constraints

### Reference Constraints

1. **Reference-First Ordering**: If article A references article B (B is in A's `referenced_articles` list), then B must be published before A. This means B's `publish_order` must be less than A's `publish_order`.

2. **Wave Reference Ordering**: If article B must be published before article A (due to reference dependency), then B must be in a wave that executes no later than A's wave. Windows are ordered lexicographically (window_00 < window_01 < window_02). Articles in the same wave are considered to publish simultaneously, so dependent articles cannot share the same wave.

### Author Constraints

3. **No Author Group Violations Within Wave**: Two articles in the same wave must not share the same `author_group`. If article A has `author_group` "ag_003" and article B also has `author_group` "ag_003", they cannot be in the same wave.

4. **Wave-Window Consistency**: All articles in the same wave must be assigned to the same window.

### Structural Constraints

5. **Complete Coverage**: Every input article must appear in the output exactly once.

6. **Valid References**: All `article_id` values in output must exist in input.

7. **Unique Publish Order**: Each `publish_order` value must be unique within a channel's schedule.

### Global Constraints

8. **Maximum Windows**: Across all three channels combined, you may use at most **5 distinct window_ids**. Window IDs are compared as strings across all three output files (e.g., if news uses "window_00" and tech also uses "window_00", that counts as 1 window, not 2).

9. **Maximum Wave Size**: Each wave may contain at most **8 articles**.

10. **Window Capacity**: Each window may contain at most **14 waves**.

11. **Wave Word Limit**: The sum of `word_count` for all articles in a single wave must not exceed **15,000 words**.

## Performance Thresholds

Your solution must meet these thresholds for each channel:

| Channel   | Throughput Score | Reviewer Balance Score | Freshness Score | Total Score |
|-----------|-----------------|------------------------|-----------------|-------------|
| News      | >= 0.74         | >= 0.73                | >= 0.68         | >= 0.72     |
| Tech      | >= 0.78         | >= 0.73                | >= 0.65         | >= 0.72     |
| Lifestyle | >= 0.76         | >= 0.72                | >= 0.63         | >= 0.70     |

Additionally:
- The global constraint of MAX_WINDOWS = 5 must be satisfied across all channels.
- All hard constraints must be satisfied (reference ordering, author group freedom, etc.)

## Constraint Verification

Before performance scoring, your solution is verified for:
1. Schema correctness (all required fields present and valid)
2. Complete coverage (all articles scheduled exactly once)
3. Reference satisfaction (no reference ordering violations)
4. Author group freedom (no conflicting authors within any wave)
5. Window/wave capacity limits
6. Global window limit

Solutions that violate any hard constraint will receive a score of 0.

## Additional Constraints

- Do not modify input files (integrity verified via SHA256)
- Output must be deterministic given the same inputs
- Solution must complete within the time limit

## How to Run

```bash
cd /app/task_file && python3 your_solution.py
```

## Deliverables

Generate the following files in `/app/task_file/output_data/`:
- `schedule_news.jsonl` - Publishing schedule for channel_news
- `schedule_tech.jsonl` - Publishing schedule for channel_tech
- `schedule_lifestyle.jsonl` - Publishing schedule for channel_lifestyle
