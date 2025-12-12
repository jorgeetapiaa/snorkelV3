# Sensor Metrics Interpolation

You are given a directory of timestamped JSON sensor files at `/data/sensors`.
Each JSON file contains an array of sensor reading objects with the following fields:
- `timestamp`: ISO 8601 UTC string ending with "Z" (e.g., "2025-10-01T03:17:00Z")
- `device_id`: string identifier for the sensor device
- `temperature_c`: float representing temperature in Celsius
- `humidity_pct`: float representing humidity percentage

Your task is to build a Python script that processes these files and produces two outputs:

1. `/output/metrics.csv` - A CSV file with hourly time-series metrics
2. `/output/summary.yaml` - A YAML summary file with device statistics

## Data Cleaning Rules

Discard any record if ANY of the following conditions are true:
- Any required key (`timestamp`, `device_id`, `temperature_c`, `humidity_pct`) is missing
- `timestamp` cannot be parsed as valid ISO 8601
- `temperature_c` is outside the range `[-40.0, 125.0]`
- `humidity_pct` is outside the range `[0.0, 100.0]`
- `temperature_c` or `humidity_pct` is NaN or infinite

## Computations

### Hourly Averages

For each `(device_id, hour_start)` combination where `hour_start` is the timestamp truncated to the hour (in UTC):
- Compute `avg_temperature_c` = mean of all `temperature_c` values
- Compute `avg_humidity_pct` = mean of all `humidity_pct` values

### Missing Hour Interpolation

For each device, construct a continuous hourly timeline from the minimum to maximum `hour_start` (inclusive) found in the cleaned data for that device.

If an hour has no valid records:
- Fill `avg_temperature_c` and `avg_humidity_pct` using linear interpolation over time
- For leading/trailing gaps (before first or after last known value), use the nearest known value (constant extrapolation)
- Set `is_interpolated = true` for filled hours
- Set `is_interpolated = false` for hours with actual data

### Daily Maxima

For each `(device_id, UTC date YYYY-MM-DD)`:
- `max_temperature_c` = maximum `temperature_c` across all valid records that day
- `max_humidity_pct` = maximum `humidity_pct` across all valid records that day

### Uptime Percentage

Expected sampling rate is 1 record per 10 minutes.

For each device:
- Define 10-minute slots from `min_timestamp` to `max_timestamp` (inclusive), aligned to 10-minute boundaries (UTC)
- A slot is "up" if it contains at least 1 valid record for that device
- `uptime_pct = 100.0 * (up_slots / total_slots)`, rounded to 2 decimal places

## Output Format: `/output/metrics.csv`

CSV with header row. Columns in exact order:
```
device_id,hour_start,avg_temperature_c,avg_humidity_pct,is_interpolated
```

Where:
- `hour_start` is formatted as `YYYY-MM-DDTHH:00:00Z`
- `avg_temperature_c` is rounded to 4 decimal places
- `avg_humidity_pct` is rounded to 4 decimal places
- `is_interpolated` is lowercase `true` or `false`

Rows must be sorted by `device_id` ascending, then `hour_start` ascending.

## Output Format: `/output/summary.yaml`

A YAML mapping with structure:
```yaml
generated_at: <ISO timestamp ending with Z, equal to the maximum timestamp in the dataset>
total_valid_records: <integer count of valid records after cleaning>
devices:
  <device_id>:
    uptime_pct: <float rounded to 2 decimals>
    hourly_range:
      start: "YYYY-MM-DDTHH:00:00Z"
      end: "YYYY-MM-DDTHH:00:00Z"
      hours: <integer count of hourly rows for this device in metrics.csv>
    daily_maxima:
      - date: "YYYY-MM-DD"
        max_temperature_c: <float rounded to 4 decimals>
        max_humidity_pct: <float rounded to 4 decimals>
      ...
```

The `daily_maxima` list must be sorted by date ascending.
The `devices` mapping should have keys sorted alphabetically.

The `total_valid_records` is the sum of all valid records across all devices after applying cleaning rules.

### Duplicate Timestamp Handling

If multiple records exist with the exact same `(device_id, timestamp)` combination, keep only the first occurrence (in file processing order, where files are processed alphabetically by filename).

## Implementation

Create `/app/compute_metrics.py` that:
- Runs with: `python /app/compute_metrics.py`
- Reads JSON files from `/data/sensors`
- Creates `/output` directory if it does not exist
- Writes `/output/summary.yaml` and `/output/metrics.csv`
