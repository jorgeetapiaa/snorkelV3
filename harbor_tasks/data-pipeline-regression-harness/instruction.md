# Data Pipeline Regression Harness

Implement a CLI regression harness that validates data transformation pipelines by comparing output files against golden reference files with advanced features including streaming mode, schema validation, parallel execution, and dependency ordering.

## Overview

Create a Python CLI tool at `/app/harness.py` that:

1. Reads `/app/tasks.yaml` declaring multiple data transformation tasks with dependencies
2. Executes transformation scripts in dependency order with optional parallel execution
3. Supports streaming mode for large file comparisons
4. Validates output schemas before comparison
5. Compares outputs against golden files using canonicalization and configurable numeric tolerances
6. Emits reports in multiple formats (JUnit XML, JSON, and text summary)

## Input Specification (`/app/tasks.yaml`)

The tasks configuration file uses the following YAML schema:

```yaml
config:
  parallel: true                    # Enable parallel execution of independent tasks
  max_workers: 2                    # Maximum parallel workers
  streaming_threshold_mb: 10        # Files above this size use streaming comparison
  report_formats: ["junit", "json", "text"]  # Output formats to generate

tasks:
  - name: "task_name"               # Unique task identifier
    input: "/app/input/..."         # Input file path (or list for multi-input)
    script: "python /app/scripts/..."  # Command to execute
    output: "/app/out/..."          # Expected output file path
    golden: "/app/golden/..."       # Golden reference file path
    depends_on: []                  # List of task names that must complete first
    timeout: 60                     # Timeout in seconds (default: 300)
    retry: 0                        # Number of retries on failure (default: 0)
    tolerance: 1.0e-6               # Numeric comparison tolerance (optional)
    schema:                         # Schema validation (optional)
      required_columns: ["col1"]    # Columns that must exist
      column_types:                 # Expected column types
        col1: "int64"
        col2: "float64"
      unique_columns: ["id"]        # Columns with unique values
      not_null_columns: ["id"]      # Columns that cannot have nulls
    canonicalize:                   # Canonicalization rules (optional)
      row_order: "sort_by_columns"  # Sorting strategy
      sort_columns: ["id", "date"]  # Columns to sort by (for sort_by_columns)
      sort_ascending: [true, false] # Sort direction per column
      json_keys: "alphabetic"       # JSON key ordering
      array_order: "sort"           # How to handle arrays in JSON: "sort", "stable"
      null_handling: "last"         # Where nulls sort: "first", "last"
    ignore_fields: ["field1"]       # Columns to skip during comparison
    ignore_patterns:                # Regex patterns for values to ignore
      timestamp: "\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}"
    remap:                          # Value transformations before comparison
      column_name: "hash_prefix:prefix_"
    compare_mode: "strict"          # "strict", "subset", "superset"
```

### Execution Modes

- **parallel: true**: Tasks without dependencies on each other execute concurrently
- **parallel: false**: Tasks execute sequentially in definition order

### Compare Modes

The comparison mode determines how outputs are compared to golden files:

- **strict**: Output must exactly match golden (after canonicalization). Row count, column names, and all values must match within tolerance.
- **subset**: Output rows must be a subset of golden rows. Every row in output must exist in golden, but golden may have additional rows.
- **superset**: Output rows must be a superset of golden rows. Every row in golden must exist in output, but output may have additional rows.

**Numeric Tolerance:** When `tolerance` is specified (e.g., `1.0e-6`), numeric values are compared with this absolute tolerance. Non-numeric values must match exactly.

### Canonicalization Options

- **row_order**:
  - `sort_by_columns`: Sort by specified columns with directions
  - `sort_by_id`: Sort by `id` column (or first column if no `id`)
  - `sort_by_date`: Sort by date/timestamp column
  - `stable`: Keep original order
  - `none`: Keep original order

- **json_keys**: 
  - `alphabetic`: Sort JSON object keys alphabetically (recursive)
  - `none`: Keep original key order

- **array_order**:
  - `sort`: Sort array elements (primitives alphabetically, objects by first key)
  - `stable`: Keep original array order

- **null_handling**:
  - `first`: Null values sort before all other values
  - `last`: Null values sort after all other values

### Remap Transformations

- `hash_prefix:prefix_`: Replace values with `prefix_` + MD5 hash (first 8 chars)
- `normalize_case:lower`: Convert to lowercase
- `normalize_case:upper`: Convert to uppercase
- `round:N`: Round numeric values to N decimal places
- `truncate:N`: Truncate strings to N characters
- `regex_replace:pattern:replacement`: Apply regex substitution

### Schema Validation

Before comparison, validate that outputs conform to the schema:
- Required columns must exist
- Column types must match (pandas dtype names: int64, float64, object, bool, datetime64)
- Unique columns must not have duplicates
- Not-null columns must not have NaN/None values

Schema validation failures are reported as errors (not failures).

### Supported File Formats

- **CSV**: Comma-separated values with header row
- **JSONL**: Newline-delimited JSON objects
- **Parquet**: Apache Parquet format
- **JSON**: Single JSON array or object

The format is detected from the file extension (`.csv`, `.jsonl`, `.json`, `.parquet`).

### Golden File Naming Convention

Golden reference files use a `.gold` extension appended to the original format extension. For example:
- `customers_segments.csv.gold` - Golden file for CSV output
- `customers_enriched.json.gold` - Golden file for JSON output
- `product_metrics.parquet.gold` - Golden file for Parquet output
- `final_report.jsonl.gold` - Golden file for JSONL output

The harness reads the format from the base extension (before `.gold`) and uses the same parsing logic as for output files.

## CLI Interface

**Single entrypoint**: `python /app/harness.py [OPTIONS]`

```bash
# Run ALL tasks in tasks.yaml, produce reports
python /app/harness.py

# Run specific tasks only
python /app/harness.py --tasks task1,task2

# Dry run (validate config without executing)
python /app/harness.py --dry-run

# Verbose output
python /app/harness.py --verbose

# Override parallel setting
python /app/harness.py --no-parallel
```

**Exit codes (required behavior):**
- `0` = all tests pass
- `1` = test failures (mismatches between output and golden)
- `2` = runtime errors (script crashes, file not found, schema violations, etc.)
- `3` = configuration errors (invalid tasks.yaml, circular dependencies)

## Script Execution (Critical Implementation Details)

**You MUST execute the transformation scripts using Python's `subprocess` module.**

For each task, execute the `script` command from the task definition:

```python
import subprocess

# Execute the script with timeout
result = subprocess.run(
    task["script"],
    shell=True,
    capture_output=True,
    text=True,
    timeout=task.get("timeout", 300)
)

# Check if script succeeded
if result.returncode != 0:
    # Script failed - mark task as error
    task_status = "error"
    error_details = result.stderr
else:
    # Script succeeded - proceed to comparison
    task_status = "passed"  # or "failed" after comparison
```

**Key requirements:**
- Use `subprocess.run()` with `shell=True` to execute shell commands
- Set `timeout` parameter from task config (default 300 seconds)
- Capture stdout/stderr with `capture_output=True` and `text=True`
- Check `returncode` - non-zero means script execution failed
- Handle `subprocess.TimeoutExpired` exception for timeouts
- Store execution duration using `time.time()` before and after
- If script fails (returncode != 0), mark task as "error" status
- If script succeeds, check if output file exists before comparison
- Retry logic: wrap subprocess.run() in a loop for `retry` attempts

**Error handling:**
```python
import time

try:
    start_time = time.time()
    result = subprocess.run(
        task["script"],
        shell=True,
        capture_output=True,
        text=True,
        timeout=task.get("timeout", 300),
        check=False  # Don't raise exception on non-zero exit
    )
    duration = time.time() - start_time
    
    if result.returncode != 0:
        # Script execution failed
        return {
            "status": "error",
            "duration_seconds": duration,
            "details": f"Script exited with code {result.returncode}: {result.stderr}"
        }
    
    # Check output file exists
    if not os.path.exists(task["output"]):
        return {
            "status": "error",
            "duration_seconds": duration,
            "details": f"Output file not created: {task['output']}"
        }
    
    # Proceed to comparison...
    
except subprocess.TimeoutExpired:
    return {
        "status": "error",
        "duration_seconds": task.get("timeout", 300),
        "details": f"Script timed out after {task.get('timeout', 300)} seconds"
    }
```

## Processing Pipeline (per task)

For each task defined in `tasks.yaml`:

1. **Wait for dependencies**: Ensure all `depends_on` tasks have completed successfully
2. **Execute transformation**: Use `subprocess.run()` to execute the `script` command with timeout
3. **Check script success**: If returncode != 0, mark as error and skip comparison
4. **Retry if needed**: On failure, retry up to `retry` times with fresh subprocess calls
5. **Verify output exists**: Ensure the output file was created by the script
6. **Load output file**: Read the output file in streaming mode if above threshold
7. **Validate schema**: Check required columns, types, uniqueness, nulls (mark as error if invalid)
8. **Load golden file**: Read the golden file
9. **Apply ignore_fields**: Remove specified columns from both datasets
10. **Apply ignore_patterns**: Replace matching values with placeholder
11. **Apply remap**: Transform specified column values in both datasets
12. **Canonicalize**: Apply row ordering, JSON normalization, null handling
13. **Compare with tolerance**: Compare values using appropriate mode
14. **Collect results**: Record pass/fail/error with details and duration

## Streaming Mode

For files larger than `streaming_threshold_mb`:
- Read files in chunks (default chunk size: 100,000 rows)
- Compare chunks incrementally
- Report first N mismatches (default: 100) before stopping
- Memory usage must stay bounded regardless of file size

## Dependency Resolution

- Build a DAG from task dependencies
- Detect and report circular dependencies (exit code 3)
- Execute tasks in topological order
- With parallel=true, execute independent tasks concurrently
- If a dependency fails, mark dependent tasks as skipped

## Output Reports

### 1. JUnit XML (`/app/test_report.xml`)

**CRITICAL: You MUST create a `<testcase>` element for EVERY task in tasks.yaml.**

Generate a valid JUnit XML report using Python's `xml.etree.ElementTree`:

```python
import xml.etree.ElementTree as ET

# Create root structure
testsuites = ET.Element("testsuites")
testsuite = ET.SubElement(testsuites, "testsuite", {
    "name": "regression_harness",
    "tests": str(len(tasks)),
    "failures": str(failure_count),
    "errors": str(error_count),
    "skipped": str(skipped_count),
    "time": f"{total_duration:.2f}"
})

# Add properties from config
properties = ET.SubElement(testsuite, "properties")
ET.SubElement(properties, "property", {
    "name": "parallel",
    "value": str(config.get("parallel", False)).lower()
})
ET.SubElement(properties, "property", {
    "name": "streaming_threshold_mb",
    "value": str(config.get("streaming_threshold_mb", 10))
})

# Add a testcase for EACH task
for task_result in task_results:
    testcase = ET.SubElement(testsuite, "testcase", {
        "name": task_result["name"],
        "classname": "regression",
        "time": f"{task_result['duration_seconds']:.2f}"
    })
    
    # Add status-specific child element
    if task_result["status"] == "failed":
        failure = ET.SubElement(testcase, "failure", {
            "message": f"Comparison failed: {task_result.get('rows_different', 0)} rows differ",
            "type": "ComparisonFailure"
        })
        failure.text = task_result.get("details", "")
    
    elif task_result["status"] == "error":
        error = ET.SubElement(testcase, "error", {
            "message": "Script execution or schema validation failed",
            "type": "ExecutionError"
        })
        error.text = task_result.get("details", "")
    
    elif task_result["status"] == "skipped":
        skipped = ET.SubElement(testcase, "skipped", {
            "message": f"Dependency failed: {', '.join(task_result.get('depends_on', []))}"
        })

# Write XML file
tree = ET.ElementTree(testsuites)
ET.indent(tree, space="  ")  # Python 3.9+
tree.write("/app/test_report.xml", encoding="UTF-8", xml_declaration=True)
```

Expected XML structure:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
  <testsuite name="regression_harness" tests="N" failures="F" errors="E" skipped="S" time="T">
    <properties>
      <property name="parallel" value="true"/>
      <property name="streaming_threshold_mb" value="10"/>
    </properties>
    <testcase name="task_name" classname="regression" time="X.X">
      <!-- For passed tests: empty element -->
    </testcase>
    <testcase name="task_name" classname="regression" time="X.X">
      <failure message="Brief description" type="ComparisonFailure">
Detailed diff information here
Row 5: column 'price' expected 10.5 ±1e-6 vs 10.7 (diff: 0.2)
      </failure>
    </testcase>
    <testcase name="task_name" classname="regression" time="X.X">
      <error message="Script failed" type="ExecutionError">
Traceback (most recent call last):
...
      </error>
    </testcase>
    <testcase name="task_name" classname="regression" time="0.0">
      <skipped message="Dependency 'other_task' failed"/>
    </testcase>
  </testsuite>
</testsuites>
```

Requirements:
- `tests` = total number of tasks
- `failures` = tasks with comparison mismatches
- `errors` = tasks with runtime/schema errors
- `skipped` = tasks skipped due to dependency failures
- Each `<testcase>` must have `name`, `classname`, and `time` attributes
- Include `<properties>` with configuration values
- Use appropriate element: `<failure>`, `<error>`, or `<skipped>`

### 2. JSON Report (`/app/test_report.json`)

**CRITICAL: The `tasks` array MUST contain an entry for EVERY task in tasks.yaml.**

Generate a structured JSON report using Python's `json` module:

```python
import json

# Build report structure
report = {
    "summary": {
        "total": len(task_results),
        "passed": sum(1 for t in task_results if t["status"] == "passed"),
        "failed": sum(1 for t in task_results if t["status"] == "failed"),
        "errors": sum(1 for t in task_results if t["status"] == "error"),
        "skipped": sum(1 for t in task_results if t["status"] == "skipped"),
        "duration_seconds": sum(t["duration_seconds"] for t in task_results)
    },
    "config": config,  # From tasks.yaml config section
    "tasks": []
}

# Add each task result
for task_result in task_results:
    task_entry = {
        "name": task_result["name"],
        "status": task_result["status"],  # "passed", "failed", "error", or "skipped"
        "duration_seconds": task_result["duration_seconds"],
        "depends_on": task_result.get("depends_on", []),
        "schema_valid": task_result.get("schema_valid", True),
        "rows_compared": task_result.get("rows_compared", 0),
        "rows_different": task_result.get("rows_different", 0),
        "details": task_result.get("details")  # Error message or diff details
    }
    report["tasks"].append(task_entry)

# Write JSON file
with open("/app/test_report.json", "w") as f:
    json.dump(report, f, indent=2)
```

Expected JSON structure:

```json
{
  "summary": {
    "total": 6,
    "passed": 3,
    "failed": 1,
    "errors": 1,
    "skipped": 1,
    "duration_seconds": 12.5
  },
  "config": {
    "parallel": true,
    "max_workers": 2,
    "streaming_threshold_mb": 10
  },
  "tasks": [
    {
      "name": "task_name",
      "status": "passed|failed|error|skipped",
      "duration_seconds": 2.5,
      "depends_on": [],
      "schema_valid": true,
      "rows_compared": 1000,
      "rows_different": 0,
      "details": null
    },
    {
      "name": "task_name",
      "status": "failed",
      "duration_seconds": 1.2,
      "depends_on": ["other_task"],
      "schema_valid": true,
      "rows_compared": 500,
      "rows_different": 15,
      "details": {
        "diff_percentage": 3.0,
        "first_differences": [
          {"row": 5, "column": "price", "expected": 10.5, "actual": 10.7, "diff": 0.2}
        ]
      }
    }
  ]
}
```

### 3. Text Summary (`/app/diff_summary.txt`)

**CRITICAL: This format is MANDATORY - all elements listed below MUST be present.**

Generate a human-readable summary with the following required structure:

```
Regression Harness Report
=========================
Config: parallel=true, workers=2, streaming_threshold=10MB

Execution Order (with dependencies):
  1. task_a (no dependencies)
  2. task_b (no dependencies)  [parallel with task_a]
  3. task_c → depends on: task_a
  4. task_d → depends on: task_a, task_b

Results (4/6 tasks passed)
--------------------------
✓ task_a (1.2s) - OK [schema: ✓, rows: 1000]
✓ task_b (0.8s) - OK [schema: ✓, rows: 500]
✗ task_c (2.1s) - FAILED [schema: ✓, rows: 800, diff: 15 (1.9%)]
  Row 5 col 'price': expected 10.50 ±1e-6 vs 10.70 (diff: 0.20)
  Row 12 col 'quantity': expected 100 vs 99 (diff: 1)
  ... and 13 more differences
✗ task_d (0.5s) - SKIPPED (dependency 'task_c' failed)
✗ task_e (1.5s) - ERROR [schema: ✗]
  Schema validation failed: column 'required_col' missing
✓ task_f (3.2s) - OK [schema: ✓, rows: 2000, streaming]

Summary
-------
Total: 6 tasks
Passed: 4, Failed: 1, Errors: 1, Skipped: 1
Duration: 8.8s
```

**MANDATORY Format Requirements:**

1. **Dependency Information** - MUST use one of these exact keywords/symbols:
   - `(no dependencies)` for tasks with no dependencies
   - `→ depends on: task1, task2` for tasks with dependencies
   - `depends on:` is also acceptable
   - Every task MUST show its dependency status

2. **Schema Validation Status** - REQUIRED in results section:
   - Display as `[schema: ✓]` or `[schema: ✗]` for every task in the results
   - This indicates whether output matched the expected schema
   - Must appear in the per-task result line

3. **Duration** - MUST ALWAYS BE POSITIVE:
   - All tasks, including skipped tasks, must have duration > 0
   - Skipped tasks: report time spent checking dependencies (typically 0.1-1.0s)
   - Never report 0.0s duration - use the actual time elapsed
   - Format: `(X.Xs)` with one decimal place

4. **Execution Order Section** - REQUIRED:
   - Must list all tasks in execution order
   - Show dependency information for each task
   - Indicate parallel execution when applicable

5. **Status Symbols** - Use visual indicators:
   - `✓` or `OK` or `PASS` for passed tasks
   - `✗` or `FAIL` or `FAILED` for failed tasks
   - Must be visually distinct

6. **Row Counts** - Show comparison metrics:
   - `[rows: N]` for passed tasks
   - `[rows: N, diff: M]` for failed tasks

## Error Handling

- **Missing/invalid tasks.yaml**: Exit with code 3 and error message
- **Circular dependencies**: Exit with code 3 with cycle details
- **Script timeout**: Mark task as error, include timeout duration
- **Script execution failure**: Mark task as error, include stderr
- **Missing output file**: Mark task as error
- **Missing golden file**: Mark task as error
- **Schema validation failure**: Mark task as error with details
- **Dependency failure**: Mark dependent tasks as skipped

## Advanced Features

### Streaming Comparison (Required for Large Files)

For files larger than `streaming_threshold_mb`, the harness **must** use streaming comparison to avoid loading entire files into memory:

```python
def compare_streaming(output_path, golden_path, chunk_size=100000):
    # Must not load entire file into memory
    # Compare chunk by chunk
    # Stop after finding max_differences mismatches (default: 100)
    # Memory usage must stay bounded regardless of file size
```

**Requirements:**
- Read and compare files in chunks (recommended: 100,000 rows per chunk)
- Stop after finding first 100 differences to avoid processing entire large files
- Report "streaming" indicator in text summary when this mode is used
- Memory usage must not grow with file size

### Parallel Execution

```python
from concurrent.futures import ThreadPoolExecutor

def execute_parallel(tasks, max_workers):
    # Build dependency graph
    # Execute ready tasks (no pending dependencies) in parallel
    # Update completed set and schedule newly ready tasks
```

### Dependency Graph

```python
def build_dag(tasks):
    # Return adjacency list representation
    # Detect cycles using DFS
    # Return topological order
```

## Module Requirements

The implementation must be at `/app/harness.py` and should:
1. Be deterministic given the same inputs
2. Handle all file formats (CSV, JSONL, JSON, Parquet)
3. Properly escape XML special characters in reports
4. Use UTF-8 encoding for all file operations
5. Bound memory usage with streaming mode
6. Handle concurrent execution safely

## Dependencies Available

The following Python packages are available:
- pandas==2.2.3
- pyarrow==18.1.0
- PyYAML==6.0.2

Standard library modules: concurrent.futures, hashlib, json, re, subprocess, threading, etc.

## Pre-configured Tasks

The `/app/tasks.yaml` file includes six specific tasks with the following names and output file paths:

1. **customer_segmentation**: Segments customers by spending patterns
   - Output: `/app/out/customers_segments.csv`
   - No dependencies

2. **sales_summary**: Summarizes sales transactions
   - Output: `/app/out/sales_summary.csv`
   - No dependencies (runs in parallel with customer_segmentation)

3. **product_metrics**: Calculates product performance metrics
   - Output: `/app/out/product_metrics.parquet`
   - No dependencies (runs in parallel with other independent tasks)

4. **customer_enrichment**: Enriches customer data with segmentation info
   - Output: `/app/out/customers_enriched.json`
   - Depends on: customer_segmentation

5. **combined_analytics**: Combines sales and product data
   - Output: `/app/out/analytics_report.csv`
   - Depends on: sales_summary, product_metrics

6. **final_report**: Generates final comprehensive report
   - Output: `/app/out/final_report.jsonl`
   - Depends on: customer_enrichment, combined_analytics

These tasks form a dependency graph where:
- Tasks 1-3 can run in parallel (no dependencies)
- Task 4 waits for task 1
- Task 5 waits for tasks 2 and 3
- Task 6 waits for tasks 4 and 5

## Example

Given the pre-configured `/app/tasks.yaml` with the above tasks:

```bash
python /app/harness.py --verbose
cat /app/test_report.xml
cat /app/test_report.json
cat /app/diff_summary.txt
```

The harness should execute transformation scripts respecting dependencies, validate schemas, compare outputs to golden files, and generate all three report formats.
