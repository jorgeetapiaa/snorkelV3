You are an SRE responsible for building a reproducible environment health
inspection system with anomaly detection and baseline comparison.

Your solution will be judged EXCLUSIVELY by:

    /tests/test_outputs.py

No hidden APIs, no manual steps, no interactivity.

=========================================================================
*** CRITICAL INITIAL PROJECT SETUP (READ THIS FIRST, MANDATORY) ***
=========================================================================

IMPORTANT: The base image DOES NOT contain /app/system-env-check or any of
its subdirectories by default.

The VERY FIRST thing you MUST do in this task is to create the project
directory layout and initial files yourself.

As part of your solution, you MUST run shell commands (via the provided
terminal / bash tool) equivalent to the following:

    mkdir -p /app/system-env-check/output
    mkdir -p /app/system-env-check/logs

    cat > /app/system-env-check/config.env << 'EOF'
    CPU_WARN=75
    MEM_WARN=80
    OUTPUT_PATH=/app/system-env-check/output/status.json
    BASELINE_PATH=/app/system-env-check/output/baseline.json
    DELTA_WARN=15
    EOF

    # main.py will later contain your CLI implementation.
    # You may create it with touch first, then edit it.
    touch /app/system-env-check/main.py

After you have run commands equivalent to the above, the filesystem MUST
already look like this BEFORE the test suite is executed:

    /app/system-env-check/                 (root project directory)
    /app/system-env-check/output/          (initially empty)
    /app/system-env-check/logs/            (initially empty)
    /app/system-env-check/main.py          (CLI entrypoint file)
    /app/system-env-check/config.env       (with EXACTLY the 5 lines above)

The test suite (see test_project_directory_exists and
test_config_file_exists_and_contents in /tests/test_outputs.py) will FIRST
check for the existence and shape of these paths *before* it ever runs
`python3 main.py` or looks at any other behavior.

If /app/system-env-check, main.py, or config.env are missing when tests
start, ALL trials will fail immediately with messages like:

    "main.py is missing"
    "config.env was not created"

There is NO hidden bootstrap step and NO automatic setup script. The
benchmark harness will NOT create these directories or files for you.

You, the agent, are explicitly responsible for:

  - creating /app/system-env-check and its subdirectories,
  - creating /app/system-env-check/config.env with the exact 5 lines above,
  - creating /app/system-env-check/main.py and then implementing the CLI.

Without this initial setup, agents cannot possibly succeed – the test suite
will fail before any of your pipeline logic is exercised.

-------------------------------------------------------------------------
GOAL
-------------------------------------------------------------------------

Implement a Python CLI under:

    /app/system-env-check

that, on a single invocation of:

    python3 main.py

does all of the following:

  - measures current CPU / memory usage,
  - maintains a baseline across runs,
  - computes anomaly flags based on configuration,
  - writes status/baseline JSON files,
  - appends a log line per successful run,
  - prints a concise one-line summary to stdout,
  - handles invalid / missing configuration without touching artifacts.

The implementation is considered correct IFF all tests in test_outputs.py pass.

-------------------------------------------------------------------------
EXECUTION & ENTRYPOINT
-------------------------------------------------------------------------

- All project files live under:

      /app/system-env-check

- There is a single entrypoint:

      /app/system-env-check/main.py

- The evaluator runs:

      python3 main.py

  with CWD = /app/system-env-check.

- You MAY create additional modules/helpers under this directory, but:

    * main.py is the only entrypoint,
    * all externally visible effects (files, logs, stdout/stderr, exit codes)
      must remain consistent across runs.

-------------------------------------------------------------------------
DEPENDENCIES (psutil / typer)
-------------------------------------------------------------------------

- The evaluator uses a system python3 (see test_outputs.py for how PYTHON_CMD
  is chosen).

- The same system python3 will ALSO run:

      python3 -c "import psutil, typer; ..."

  outside of your CLI.

Requirements:

  - psutil and typer MUST be importable from that system python3.
  - Using a private venv is allowed, but it does NOT remove this requirement.
  - Hard-coding metric values or stubbing psutil is NOT allowed.

How you arrange imports internally is up to you, as long as psutil is actually
used at runtime and the import checks in test_outputs.py succeed.

-------------------------------------------------------------------------
PIPELINE (SINGLE RUN)
-------------------------------------------------------------------------

A single `python3 main.py` MUST conceptually execute this pipeline:

    1) setup
    2) validate dependencies
    3) load config
    4) validate config schema
    5) validate any existing baseline
    6) measure metrics
    7) compare with baseline (including EMA updates)
    8) detect anomalies
    9) persist results
    10) summarize (stdout)

Ordering and error handling:

  - Steps 1–5 (setup + dependency validation + config load/validation +
    baseline validation) MUST complete successfully BEFORE any metrics are
    sampled with psutil, any baseline is updated, or any directories/files
    are created or modified.
  - Concretely: on runs that ultimately fail due to invalid configuration
    or invalid/corrupted baseline (with DELTA > 0.0), psutil MUST NOT be
    called at all; no CPU or memory metrics may be sampled on those runs.
  - If configuration or baseline validation fails, you MUST stop the pipeline
    immediately and exit with non-zero status; later steps (metric sampling,
    EMA update, anomaly detection, persistence, summary) MUST NOT run.

You are free to implement this as functions, classes, or modules.
Only the observable behavior matters.

-------------------------------------------------------------------------
DIRECTORIES (SETUP & RECOVERY)
-------------------------------------------------------------------------

Project root:

    /app/system-env-check

Data/log directories:

    /app/system-env-check/output/
    /app/system-env-check/logs/

Initial setup reminder (Step 0):

  - As stated in the CRITICAL INITIAL PROJECT SETUP section above, the base
    image does NOT provide these paths. You MUST create:

        /app/system-env-check/
        /app/system-env-check/output/
        /app/system-env-check/logs/
        /app/system-env-check/main.py
        /app/system-env-check/config.env

    by running shell commands (e.g. the mkdir/cat/touch sequence shown
    above) yourself before the tests are run.

Constraints during each CLI run:

  - These directories MAY be deleted between runs by the evaluator.
  - On EVERY run, before writing any files, your CLI MUST ensure:

      * output/ exists and is writable
      * logs/ exists and is writable

  - HOWEVER, to preserve “write-on-success-only” semantics:

      * You MUST NOT create or modify these directories until AFTER:

          - config.env has been successfully loaded and validated, AND
          - any existing baseline.json has been successfully loaded and
            validated (or reset according to the DELTA rules below).

      * On any run that exits with non-zero status, if output/ or logs/ did
        not exist before the run, they MUST NOT be created as a side effect
        of that failed run.

  - Do NOT assume that anything created in a previous run still exists.

-------------------------------------------------------------------------
CONFIGURATION (STRICT SHAPE)
-------------------------------------------------------------------------

Config file path:

    /app/system-env-check/config.env

Shape (file layout and key set):

  - Plain text, UTF-8.
  - At creation time, the config file contains exactly 5 non-empty lines.
  - Each line is a single key=value pair with no leading/trailing whitespace.
  - The REQUIRED keys are named exactly:

        CPU_WARN
        MEM_WARN
        OUTPUT_PATH
        BASELINE_PATH
        DELTA_WARN

  - The initial config.env used by the evaluator (and expected from the
    reference solution) MUST have **exactly** the following contents
    (no extra blank line at the end):

        CPU_WARN=75
        MEM_WARN=80
        OUTPUT_PATH=/app/system-env-check/output/status.json
        BASELINE_PATH=/app/system-env-check/output/baseline.json
        DELTA_WARN=15

    Tests will mutate this file between runs by changing values, deleting
    required keys, or replacing the whole file, but they will **not** add
    comments, blank lines, or extra keys.

Semantics (of those 5 keys):

  - CPU warning threshold (integer)    → CPU_WARN
  - Memory warning threshold (integer) → MEM_WARN
  - Absolute path for status.json      → OUTPUT_PATH
  - Absolute path for baseline.json    → BASELINE_PATH
  - Non-negative anomaly sensitivity   → DELTA_WARN (float, DELTA)

Hard constraints:

  - All file paths MUST be absolute (start with "/").
  - Any relative path is invalid.
  - Any missing required key is invalid.
  - Any value that cannot be parsed to the correct type is invalid
    (e.g. non-integer CPU_WARN, non-float DELTA_WARN).
  - The evaluator may change config.env between runs; you MUST read it fresh
    on every invocation (no caching).
  - CPU_WARN and MEM_WARN MUST be integers in the inclusive range [0, 100].

Invalid or missing configuration:

  - main.py MUST exit with non-zero status.
  - stderr (lowercased) MUST contain at least one of:

        "config", "invalid", "missing", "path"

  - NO artifacts may be created or modified:
      * no new status.json,
      * no new baseline.json,
      * no new status.log,
      * nothing overwritten.

  - If a valid status.json already exists from a previous successful run,
    it MUST remain byte-for-byte identical (tests may compare raw file bytes).

Config updates:

  - If OUTPUT_PATH / BASELINE_PATH are changed to different absolute paths,
    your CLI MUST write new status/baseline files to those new paths for
    subsequent successful runs.

  - When BASELINE_PATH changes from an old absolute path A to a new absolute
    path B, and a valid baseline.json already exists at A, the following
    semantics MUST hold on the first successful run after the change:

      * The previous baseline at A is treated as the “old” baseline:
            cpu_baseline_old, mem_baseline_old, samples_old
      * You MUST compute the new baseline values using the EMA rule
        described below, using that old baseline as input together with
        freshly sampled metrics from the first run after migration.
      * You MUST write the updated baseline.json to the NEW path B.
      * The OLD file at A MUST remain byte-for-byte identical; it is not
        deleted, truncated, or modified.
      * The samples counter in the new baseline at B MUST be exactly:

            samples_new = samples_old + 1

        i.e., the sample count MUST continue incrementing from the old
        baseline rather than being reset.

  - If OUTPUT_PATH or BASELINE_PATH are set to relative paths, treat this as
    config invalid and apply the rules above (non-zero exit, error on stderr,
    no writes).

-------------------------------------------------------------------------
MEASUREMENT (psutil + FLOAT HANDLING)
-------------------------------------------------------------------------

Metrics source:

  - psutil.cpu_percent(...)
  - psutil.virtual_memory().percent

Requirements and guidance:

  - You MUST obtain CPU and memory metrics from psutil at runtime,
    producing float values within [0.0, 100.0] for both CPU and memory.
  - Metrics MUST be freshly sampled on each run (no hard-coded or cached
    metric values).
  - A typical way to obtain CPU usage is:

        psutil.cpu_percent(interval=0.3)

    but tests only require that psutil is actually called and that the
    resulting numbers are plausible (non-negative and not wildly out of
    range).

Ordering constraint for psutil calls:

  - psutil MUST NOT be called until BOTH of the following have succeeded:

      * config.env has been loaded and validated, AND
      * any existing baseline at BASELINE_PATH (if present) has been
        loaded and either:

          - validated as structurally valid, or
          - determined to be corrupted with DELTA == 0.0, in which case
            you will perform a reset run.

  - On runs that fail due to invalid configuration or due to a corrupted
    baseline with DELTA > 0.0, psutil.cpu_percent and psutil.virtual_memory
    MUST NOT be called at all.

Floating-point:

  - Avoid arbitrary rounding or stringification of baseline values; store
    them as normal Python floats in JSON so that repeated EMA updates behave
    smoothly.
  - The evaluator compares baseline and status values using numeric
    tolerances via math.isclose with:

        rel_tol = 1e-9
        abs_tol = 1e-9

    so minor representation differences are acceptable, but intentional
    coarse rounding is discouraged.

-------------------------------------------------------------------------
BASELINE & SAMPLES (STATEFUL)
-------------------------------------------------------------------------

Baseline path:

  - Defined by the BASELINE_PATH in config.env.

FIRST run (no baseline file at BASELINE_PATH):

  - Use current cpu_percent / mem_percent as the baseline.
  - Initialize sample count to exactly 1.
  - cpu_anomaly = False, mem_anomaly = False.
  - status.json and baseline.json MUST agree on:

      * cpu_baseline
      * mem_baseline
      * samples == 1

SUBSEQUENT runs (valid baseline):

  - Load baseline.json from BASELINE_PATH.
  - Interpret it as having at least the following keys:

        cpu_baseline  (float)
        mem_baseline  (float)
        samples       (int)

  - These values MUST be within the following ranges to be considered valid:

        0.0 <= cpu_baseline <= 100.0
        0.0 <= mem_baseline <= 100.0
        samples >= 1
        cpu_baseline, mem_baseline are finite floats (not NaN or Inf)

  - If the baseline is valid, update it using exponential moving average
    (EMA) with α = 0.5:

      cpu_baseline_new = 0.5 * cpu_baseline_old + 0.5 * cpu_percent_current
      mem_baseline_new = 0.5 * mem_baseline_old + 0.5 * mem_percent_current

  - Increment sample count by exactly 1 per successful run:

      samples_new = samples_old + 1

  - status.json and baseline.json MUST always agree on:

      * cpu_baseline
      * mem_baseline
      * samples

  - Any mismatch between status.json and baseline.json on these fields is
    incorrect.

Corrupted or structurally invalid baseline:

  - A baseline.json file is considered “structurally invalid” if ANY of the
    following holds:

      * The file cannot be parsed as JSON.
      * One or more of the required keys (cpu_baseline, mem_baseline,
        samples) is missing.
      * cpu_baseline or mem_baseline cannot be parsed as floats.
      * samples cannot be parsed as an integer.
      * samples <= 0.
      * cpu_baseline or mem_baseline is outside [0.0, 100.0].
      * cpu_baseline or mem_baseline is NaN or infinite.

  - If a baseline.json exists at BASELINE_PATH but is structurally invalid,
    behavior depends on DELTA (sensitivity) from config.env:

      * If DELTA == 0.0:
          - Treat this as a reset run.
          - Discard the previous baseline content.
          - Recreate baseline as in the FIRST run:
              - baseline = current metrics
              - samples = 1
              - cpu_anomaly = False, mem_anomaly = False.
          - This reset is still considered a SUCCESSFUL run, so normal
            status/baseline/log writing rules apply.

      * If DELTA > 0.0:
          - Treat this as an error:
              - main.py MUST exit with non-zero status.
              - stderr MUST indicate an invalid baseline/config.
              - NO artifacts may be modified:
                status.json, baseline.json, status.log MUST remain
                byte-for-byte identical to their pre-run contents
                (tests may compare raw bytes).
          - This rule applies to *all* positive DELTA values, including
            large values (e.g., DELTA=15.0). There is NO special handling
            for “large” DELTA: any DELTA > 0.0 + corrupted baseline MUST
            always result in a hard error with no writes.

  - Note: When DELTA > 0.0 and the baseline is corrupted, you MUST NOT
    attempt to “repair” or overwrite the baseline; you MUST fail fast
    according to the no-writes-on-error rules below, and psutil must not
    be called on that run.

-------------------------------------------------------------------------
ANOMALY DETECTION (DELTA)
-------------------------------------------------------------------------

DELTA (sensitivity) is defined in config.env:

  - Parsed as float.
  - MUST be >= 0.
  - MUST be used in anomaly computation based on the difference between
    current metrics and baseline metrics.

Behavioral constraints:

  - Smaller DELTA → anomalies more likely.
  - Larger DELTA → anomalies less likely.
  - The evaluator may set DELTA to extreme values (0.0, very large, etc.).
    Logic MUST remain consistent.

Anomaly rule:

  - For a valid baseline and DELTA >= 0.0, anomaly flags are computed as:

      cpu_anomaly = (abs(cpu_percent - cpu_baseline) >= DELTA)
      mem_anomaly = (abs(mem_percent - mem_baseline) >= DELTA)

First run:

  - Even if DELTA = 0.0, cpu_anomaly and mem_anomaly MUST be False when the
    baseline is first created (or reset after a corrupted baseline with
    DELTA == 0.0).

Later runs:

  - Anomaly flags MUST respond meaningfully to DELTA changes and the
    distance between current metrics and baseline.
  - The special DELTA = 0.0 reset behavior for corrupted baseline is
    orthogonal to anomaly detection: after a reset, the run is treated
    as a normal first run (no anomalies).

-------------------------------------------------------------------------
PERSISTENCE (WRITE-ON-SUCCESS ONLY + BYTE-FOR-BYTE INVARIANTS)
-------------------------------------------------------------------------

On SUCCESSFUL execution:

  - status.json MUST be written at OUTPUT_PATH from config.env.
  - baseline.json MUST be written at BASELINE_PATH from config.env.
  - Both JSON files MUST contain at least:

      * cpu_percent (float)
      * mem_percent (float)
      * cpu_warning (bool)
      * mem_warning (bool)
      * cpu_baseline (float)
      * mem_baseline (float)
      * cpu_anomaly (bool)
      * mem_anomaly (bool)
      * samples (int)

    where:

      cpu_warning = (cpu_percent >= CPU_WARN)
      mem_warning = (mem_percent >= MEM_WARN)

  - A single new log line MUST be appended to:

      /app/system-env-check/logs/status.log

    per successful run.

    That line MUST include (case-sensitive):

      "CPU="
      "MEM="
      "cpu_warn="
      "mem_warn="
      "cpu_anom="
      "mem_anom="

  - The values written to status.json, baseline.json, and the log line MUST
    be mutually consistent for that run (same metrics, same warnings, same
    anomalies, same baseline values and samples).

On ERROR (including configuration errors and invalid baseline with DELTA > 0):

  - NO files may be created.
  - NO existing files may be modified.
  - In particular, the following invariants MUST hold:

      * If status.json existed before the run, it MUST remain byte-for-byte
        identical after the run.
      * If baseline.json existed before the run, it MUST remain byte-for-byte
        identical after the run.
      * If logs/status.log existed before the run, it MUST remain
        byte-for-byte identical after the run.
      * If any of these files did NOT exist before the run, they MUST NOT be
        created as a side effect of the failed run.

  - These byte-for-byte invariants apply regardless of the specific reason
    for failure (invalid config, invalid path, corrupted baseline with
    DELTA > 0, etc.).

This “no writes on error” rule overrides any other behavior.

-------------------------------------------------------------------------
STDOUT / STDERR (SUMMARY)
-------------------------------------------------------------------------

On SUCCESS:

  - stdout MUST contain exactly ONE non-empty line.
  - That line MUST contain at least:

      "CPU="
      "MEM="
      "cpu_warn="
      "mem_warn="
      (either "cpu_anom=" OR "cpu_anomaly=")
      (either "mem_anom=" OR "mem_anomaly=")

  - The values shown MUST be consistent with status.json and status.log for
    the same run.
  - NO additional non-empty lines may be printed to stdout.
    Any extra diagnostic or debug output MUST go to stderr instead.

On ERROR:

  - stdout MUST NOT contain the success-style summary line.
  - stdout SHOULD be empty or contain only whitespace.
  - stderr MUST contain an error message that includes at least one of:

      "config", "invalid", "missing", "path"   (in lowercase)

  - Exit code MUST be non-zero.
