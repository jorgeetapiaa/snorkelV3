# Stratified Reservoir Sampling with ASCII Calendar Heatmap

## Task Overview
Implement a Python script `/app/events_report.py` that reads a CSV file with timestamped, categorized events, uses stratified reservoir sampling to bound memory usage, and produces an ASCII report with a calendar heatmap and per-category bar charts.

## Input Specification

### Input File: `/app/events.csv`

The CSV file contains event data with the following columns:
- **timestamp**: ISO8601 UTC datetime with trailing 'Z' (e.g., "2024-02-01T08:15:00Z")
  - Note: Python's `datetime.fromisoformat()` requires replacing 'Z' with '+00:00' before parsing
- **category**: String identifier for the event type (e.g., "signup", "purchase", "error")
- Additional columns may be present and should be ignored

**Important**: The CSV may contain any number of categories with any names. Your solution must handle arbitrary categories dynamically - do NOT hardcode specific category names or counts.

### Error Handling
If the input CSV is malformed (missing required columns, invalid timestamps, etc.), the script must:
- Exit with a non-zero status code
- Print a clear error message to stderr describing the problem

## Processing Requirements

Your task is to implement a script that reads `/app/events.csv` with columns
'timestamp' (ISO8601 UTC) and 'category' (string). Use stratified reservoir
sampling (1000 events per category, seed=42) to bound memory while streaming.

1. Find max timestamp, define "last month" as the previous calendar month:
   - If max_timestamp is in March 2024, last month = February 2024
   - If max_timestamp is in January 2024, last month = December 2023
   - Process only events where timestamp.date() falls in last month range

2. Count daily totals and per-category totals for last month only:
   - Daily totals: { "2024-02-01": 45, "2024-02-02": 23, ... }
   - Category totals: { "signup": 1500, "purchase": 800, ... }
   - Use exact streaming counts, not reservoir contents (reservoir for memory bound only)
   - Counts must reflect ALL events in the last month, even if they exceed the reservoir size

3. Apply stratified reservoir sampling:
   - Maintain a separate reservoir for each category
   - Each reservoir holds at most k=1000 events
   - Use random seed 42 for deterministic sampling
   - The reservoir is for memory efficiency only - do NOT use reservoir contents for counting

## Output Requirements

### Output File: `/app/report.txt`

Generate `/app/report.txt` with the following structure:
   - Header showing period (YYYY-MM-DD to YYYY-MM-DD)
   - ASCII calendar heatmap (Monday-Sunday columns, intensity tiers: . * # @)
   - Legend explaining intensity scale (.=0, *=1-5, #=6-20, @=21+)
   - Horizontal bar chart with max width 60 chars using █ character

## Output Format Requirements

The report MUST follow this exact structure:

### Header (Lines 1-4)
```
======================================================================
Event Activity Report (Last Month)
Period: YYYY-MM-DD to YYYY-MM-DD (N days)
======================================================================

```

- Line 1: Exactly 70 `=` characters
- Line 2: Exactly `Event Activity Report (Last Month)`
- Line 3: Exactly `Period: YYYY-MM-DD to YYYY-MM-DD (N days)` where dates are the first and last day of last month, and N is the number of days
- Line 4: Exactly 70 `=` characters
- Line 5: Empty line

### Calendar Heatmap
```
Daily Activity Heatmap
     Mon  Tue  Wed  Thu  Fri  Sat  Sun
  1:  .    .    .    .    *    .    .
  2:  .    .    #    .    .    .    .
...
 31:  @    .    .

```

- Title: Exactly `Daily Activity Heatmap`
- Header row: Exactly `     Mon  Tue  Wed  Thu  Fri  Sat  Sun` (5 spaces before Mon, 2 spaces between days)
- Each data row: `[day]:` followed by 7 cells (one per weekday), each cell is the intensity character surrounded by 2 spaces
  - Day label format: right-aligned in 3 characters, followed by `:` (e.g., `  1:`, ` 15:`, ` 31:`)
  - Cell format: 2 spaces, intensity character, 2 spaces (total 5 chars per cell)
  - Intensity tiers MUST use exactly these characters:
    - `.` for 0 events
    - `*` for 1-5 events
    - `#` for 6-20 events
    - `@` for 21+ events
  - Each row shows one day's intensity in the correct weekday column
  - Trailing days show partial weeks

### Legend (after heatmap)
```

Legend
. = 0
* = 1-5
# = 6-20
@ = 21+

```

- Empty line before legend
- Exactly `Legend` (no colon)
- Four lines showing tier mappings in exact format: `[char] = [range]`
- Empty line after legend

### Bar Chart
```
Top Categories by Volume
category1 (1500) ████████████████████████████████████████████████████████████
category2 (800) ████████████████████████████████
category3 (150) ██████
----------------------------------------------------------------------
```

- Title: Exactly `Top Categories by Volume`
- Categories sorted by count descending, then alphabetically
- Format: `[category] ([count]) [bars]`
  - Category name, space, count in parentheses, space, bar characters
  - Use `█` character (U+2588 Full Block)
  - **Bar width calculation**: 
    - Maximum count gets exactly 60 characters
    - Other categories scale proportionally: `round((count / max_count) * 60)`
    - Ensure the category with max count always gets exactly 60 bars
    - Bar width is capped at 60 characters maximum
  - Example: If max=8, then category with count=6 gets `round(6/8 * 60)` = 45 bars
- Final line: Exactly 70 `-` characters (footer separator)

### Example Complete Output
```
======================================================================
Event Activity Report (Last Month)
Period: 2024-02-01 to 2024-02-29 (29 days)
======================================================================

Daily Activity Heatmap
     Mon  Tue  Wed  Thu  Fri  Sat  Sun
  1:  .    *    #    @    *    .    .
  2:  .    .    *    .    .    .    .
...
 29:  *    .    .

Legend
. = 0
* = 1-5
# = 6-20
@ = 21+

Top Categories by Volume
signup (1500) ████████████████████████████████████████████████████████████
purchase (800) ████████████████████████████████
error (150) ██████
----------------------------------------------------------------------
```

Input CSV schema:
- timestamp: ISO8601 datetime string (UTC) with trailing 'Z' (e.g., "2024-02-01T08:15:00Z")
- Note: Use timestamp_str.replace('Z', '+00:00') before passing to datetime.fromisoformat()
- category: String (e.g., "signup", "purchase", "error")
- Additional columns are ignored
- Malformed CSV should exit with non-zero status and error message

## Implementation Constraints
- Script entrypoint: `python /app/events_report.py`
- Fixed random seed: 42
- Reservoir size per category: k=1000
- Output file: `/app/report.txt`
- Deterministic output: same input must always produce identical output

## Concrete Example

### Example Input CSV (`/app/events.csv`)
```csv
timestamp,category
2024-03-15T10:00:00Z,signup
2024-03-16T11:30:00Z,purchase
2024-02-01T08:15:00Z,signup
2024-02-01T09:45:00Z,purchase
2024-02-02T10:20:00Z,error
2024-02-02T12:30:00Z,signup
2024-02-05T14:15:00Z,purchase
2024-02-05T15:30:00Z,signup
2024-02-05T16:45:00Z,purchase
2024-02-05T17:00:00Z,error
2024-02-10T09:30:00Z,signup
2024-02-10T10:45:00Z,signup
2024-02-10T11:00:00Z,purchase
2024-02-15T13:20:00Z,error
2024-02-15T14:50:00Z,signup
2024-02-20T16:30:00Z,purchase
2024-02-20T17:00:00Z,purchase
2024-02-20T18:30:00Z,signup
2024-02-25T09:15:00Z,error
2024-02-25T10:45:00Z,error
2024-02-29T12:00:00Z,signup
```

### Expected Output (`/app/report.txt`)

Given the input above, where the max timestamp is in March 2024, the "last month" is February 2024. Only February events should be counted. The report should contain:
- Header with period "2024-02-01 to 2024-02-29 (29 days)"
- A heatmap showing activity for all 29 days of February (with appropriate intensity characters)
- Bar chart showing: signup (8), purchase (6), error (5)

**Note**: The exact formatting must follow the specification above. Pay careful attention to:
- Exact spacing in the heatmap (5 spaces before Mon, 2 spaces between days, 7 cells per row)
- Day labels right-aligned in 3 characters
- Bar width calculation for proportional scaling
- All separator lines using exactly 70 characters

## Key Requirements Summary
1. **Input**: Read `/app/events.csv` with timestamp and category columns
2. **Error handling**: Exit with non-zero status on malformed input
3. **Date logic**: Determine "last month" from max timestamp in CSV
4. **Counting**: Stream through data, count ALL events (not capped by reservoir)
5. **Sampling**: Use stratified reservoir sampling (k=1000 per category, seed=42) for memory efficiency
6. **Output**: Generate `/app/report.txt` with exact formatting as specified above
