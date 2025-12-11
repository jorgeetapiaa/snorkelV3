#!/usr/bin/env python3
"""
Events Report Generator with Stratified Reservoir Sampling and ASCII Visualization.

Reads /app/events.csv, applies stratified reservoir sampling per category (k=1000),
filters to last calendar month, and generates /app/report.txt with calendar heatmap
and per-category bar charts.
"""

import csv
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import DefaultDict
from collections import defaultdict


def parse_timestamp(timestamp_str: str) -> datetime:
    """Parse ISO8601 timestamp string."""
    return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))


def read_events_csv(csv_path: str) -> tuple[list[tuple[datetime, str]], datetime | None]:
    """
    Read CSV file and extract timestamps and categories.
    Returns list of (datetime, category) tuples and max timestamp.
    Exits with error if CSV is malformed.
    """
    events = []
    max_timestamp = None

    try:
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None or 'timestamp' not in reader.fieldnames or 'category' not in reader.fieldnames:
                raise ValueError("CSV must have 'timestamp' and 'category' columns")

            for row_num, row in enumerate(reader, start=2):
                try:
                    timestamp = parse_timestamp(row['timestamp'].strip())
                    category = row['category'].strip()
                    if not category:
                        raise ValueError("Missing category value")
                    events.append((timestamp, category))

                    if max_timestamp is None or timestamp > max_timestamp:
                        max_timestamp = timestamp
                except (ValueError, KeyError) as e:
                    print(f"Error: Malformed CSV at row {row_num}: {e}", file=sys.stderr)
                    sys.exit(1)

    except FileNotFoundError:
        print(f"Error: {csv_path} not found", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading CSV: {e}", file=sys.stderr)
        sys.exit(1)

    return events, max_timestamp


def get_last_month_range(max_timestamp: datetime) -> tuple[datetime, datetime]:
    """
    Get the first and last day of the last calendar month.
    If max_timestamp is in March 2024, return Feb 1-29 2024.
    If max_timestamp is in January 2024, return Dec 1-31 2023.
    """
    year = max_timestamp.year
    month = max_timestamp.month

    # Get the first day of the current month (where max_timestamp is)
    first_of_current = datetime(year, month, 1)

    # Get the last day of previous month (which is day 0 of current month)
    last_of_previous = first_of_current - timedelta(days=1)

    # Get the first day of previous month
    first_of_previous = datetime(last_of_previous.year, last_of_previous.month, 1)

    return first_of_previous, last_of_previous


def stratified_reservoir_sampling(
    events: list[tuple[datetime, str]],
    last_month_start: datetime,
    last_month_end: datetime,
    k: int = 1000,
    seed: int = 42
) -> tuple[DefaultDict[str, list[tuple[datetime, str]]], DefaultDict[str, int], DefaultDict[str, int]]:
    """
    Apply stratified reservoir sampling per category for events in last month.
    Returns (reservoirs_dict, category_counts, daily_counts).
    """
    random.seed(seed)

    reservoirs: DefaultDict[str, list[tuple[datetime, str]]] = defaultdict(list)
    category_counts: DefaultDict[str, int] = defaultdict(int)
    daily_counts: DefaultDict[str, int] = defaultdict(int)

    for timestamp, category in events:
        # Only process events in the last month
        if last_month_start.date() <= timestamp.date() <= last_month_end.date():
            # Update counts
            category_counts[category] += 1
            daily_counts[timestamp.date().isoformat()] += 1

            # Stratified reservoir sampling
            if len(reservoirs[category]) < k:
                reservoirs[category].append((timestamp, category))
            else:
                r = random.randint(0, category_counts[category] - 1)
                if r < k:
                    reservoirs[category][r] = (timestamp, category)

    return reservoirs, category_counts, daily_counts


def get_intensity_tier(count: int) -> str:
    """Map count to intensity character: . * # @"""
    if count == 0:
        return '.'
    elif count <= 5:
        return '*'
    elif count <= 20:
        return '#'
    else:
        return '@'


def generate_calendar_heatmap(
    last_month_start: datetime,
    last_month_end: datetime,
    daily_counts: DefaultDict[str, int]
) -> list[str]:
    """Generate ASCII calendar heatmap with one row per day showing weekday position."""
    lines: list[str] = []
    lines.append("Daily Activity Heatmap")
    lines.append("     Mon  Tue  Wed  Thu  Fri  Sat  Sun")

    # Generate one row per day, showing intensity in the correct weekday column
    current = last_month_start
    while current <= last_month_end:
        weekday = current.weekday()  # 0=Mon, 6=Sun
        count = daily_counts.get(current.date().isoformat(), 0)
        intensity = get_intensity_tier(count)
        
        # Build row with dots for all days, intensity for current weekday
        row_cells = []
        for i in range(7):
            if i == weekday:
                row_cells.append(f"  {intensity}  ")
            else:
                row_cells.append("  .  ")
        
        row_str = "".join(row_cells)
        lines.append(f"{current.day:3d}:{row_str}")
        current += timedelta(days=1)

    return lines


def generate_bar_chart(category_counts: DefaultDict[str, int]) -> list[str]:
    """Generate horizontal bar chart for top categories by volume."""
    lines: list[str] = []
    lines.append("Top Categories by Volume")

    if not category_counts:
        return lines

    sorted_categories = sorted(
        category_counts.items(), key=lambda item: (-item[1], item[0])
    )
    max_count = sorted_categories[0][1]
    max_width = 60

    for category, count in sorted_categories:
        if max_count == 0:
            bar_width = 0
        else:
            bar_width = round((count / max_count) * max_width)
            if count == max_count and count > 0:
                bar_width = max_width
        bar_width = min(bar_width, max_width)
        bar = '█' * bar_width
        lines.append(f"{category} ({count}) {bar}")

    return lines


def generate_report(
    last_month_start: datetime,
    last_month_end: datetime,
    daily_counts: DefaultDict[str, int],
    category_counts: DefaultDict[str, int]
) -> str:
    """Generate the complete report."""
    lines: list[str] = []

    header_separator = '=' * 70
    footer_separator = '-' * 70

    lines.append(header_separator)
    lines.append("Event Activity Report (Last Month)")

    # Period
    num_days = (last_month_end - last_month_start).days + 1
    period_str = f"Period: {last_month_start.date()} to {last_month_end.date()} ({num_days} days)"
    lines.append(period_str)
    lines.append(header_separator)
    lines.append("")

    lines.extend(generate_calendar_heatmap(last_month_start, last_month_end, daily_counts))
    lines.append("")

    legend_lines = [
        "Legend",
        ". = 0",
        "* = 1-5",
        "# = 6-20",
        "@ = 21+",
    ]
    lines.extend(legend_lines)
    lines.append("")

    lines.extend(generate_bar_chart(category_counts))
    lines.append(footer_separator)

    return '\n'.join(lines)


def main():
    """Main entry point."""
    # Support both /app hardcoded paths and current directory (for testing)
    csv_path = '/app/events.csv'
    output_path = '/app/report.txt'
    
    # If /app/events.csv doesn't exist, try current directory
    if not Path(csv_path).exists() and Path('events.csv').exists():
        csv_path = 'events.csv'
        output_path = 'report.txt'

    # Read CSV
    events, max_timestamp = read_events_csv(csv_path)

    if max_timestamp is None:
        print("Error: No valid events found in CSV", file=sys.stderr)
        sys.exit(1)

    # Determine last month range
    last_month_start, last_month_end = get_last_month_range(max_timestamp)

    # Apply stratified reservoir sampling
    reservoirs, category_counts, daily_counts = stratified_reservoir_sampling(
        events, last_month_start, last_month_end, k=1000, seed=42
    )

    # Generate report
    report = generate_report(last_month_start, last_month_end, daily_counts, category_counts)

    # Write output
    try:
        with open(output_path, 'w') as f:
            f.write(report)
    except Exception as e:
        print(f"Error writing report: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
