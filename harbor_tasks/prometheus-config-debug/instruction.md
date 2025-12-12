A Prometheus server fails to start due to schema and semantic errors in its configuration files.

**Files to debug:**

- Main config: /app/prometheus.yml
- Rules file: /app/rules/alerts.yml
- Dummy target: /app/dummy_target.py (serves metrics on port 8000)

**The main configuration has these types of problems:**

1. YAML structural issues (incorrect indentation hierarchy)
2. Duplicate configuration keys causing data loss
3. Invalid relabel_configs (typos in action names, missing required source_labels field for replace/keep/drop)
4. Invalid metric_relabel_configs (typos in action names, missing required source_labels field for replace/keep/drop)
5. Incorrect external_labels format
6. Invalid boolean values
7. scrape_timeout greater than scrape_interval
8. Invalid scheme values
9. Invalid metrics_path values
10. Incorrectly ordered or misplaced relabel config entries

**The alerting rules file has these problems:**

1. Missing required 'expr' field in alert definitions
2. Invalid duration formats
3. Labels defined as lists instead of maps
4. Recording rules using wrong key names
5. Invalid alert expressions

Note: The files have NO encoding issues (no BOM, no tabs). All problems are schema/semantic errors that promtool may report.

**CRITICAL: Semantic Validation Beyond Promtool**

⚠️ This configuration contains BOTH types of errors:

1. **Syntactic errors**: promtool WILL catch these (typos, invalid formats, YAML structure)
2. **Semantic errors**: promtool CANNOT catch these (missing required fields that are syntactically valid)

**MANDATORY TEST REQUIREMENT - MUST FIX**: Every `relabel_config` and `metric_relabel_config` entry with `action: replace`, `action: keep`, or `action: drop` MUST include a `source_labels` field. This is a strict requirement enforced by tests - your solution will FAIL if any entry is missing this field.

**You MUST manually check and fix ALL `relabel_configs` and `metric_relabel_configs` entries across ALL THREE jobs (prometheus, dummy, node) to ensure every entry with action replace/keep/drop has a `source_labels` field.**

**Requirements:**

- Must have exactly ONE scrape_configs: key at root level
- Must have exactly THREE scrape jobs: prometheus, dummy, and node
- **CRITICAL**: The 'prometheus' job must be properly configured to scrape localhost:9090 (Prometheus self-monitoring). This job must be fixed and functional - tests verify that Prometheus is actually scraping itself by checking for the prometheus_build_info metric. All errors in the prometheus job configuration must be fixed for it to work correctly.
- evaluation_interval must be directly under the global section
- external_labels must be a key-value map (not a list) containing 'env' and 'team' keys
- All relabel actions in both relabel_configs and metric_relabel_configs must be valid: replace, keep, drop, hashmod, labelmap, labeldrop, labelkeep
- **MANDATORY TEST REQUIREMENT**: Every relabel_config and metric_relabel_config entry with action=replace/keep/drop MUST have source_labels. Tests will FAIL if this requirement is not met. You must check ALL entries across ALL THREE jobs (prometheus, dummy, node).
- All alerts must have an 'expr' field
- Duration values must use valid format (e.g., 5m, 1h, 30s)
- Recording rules must use 'expr' not 'expression'
- Alert labels must be maps, not lists
- The dummy target at http://localhost:8000/metrics must serve a 'dummy_up' metric
- The rules file contains three alerts (HighMemoryUsage, TargetDown, SlowScrape) that must all be fixed and loadable
- The rules file contains two recording rules (job:up:sum, instance:node_memory:usage) that must use 'expr'
- If scrape_timeout is specified in a job, it must be less than or equal to the global scrape_interval
- If scheme is specified, it must be 'http' or 'https'
- If honor_labels or honor_timestamps are specified, they must be proper YAML booleans (true/false)
- Prometheus API endpoints (/api/v1/targets, /api/v1/rules) must be functional after startup
- **MANDATORY TEST REQUIREMENT**: Tests verify that metric_relabel_configs are correctly applied. Specifically, the prometheus job's metric_relabel_configs must correctly drop go_* metrics (tests query for go_goroutines{job="prometheus"} and expect no results). All errors in metric_relabel_configs (typos in action names, missing source_labels) must be fixed for them to work correctly.
- **MANDATORY TEST REQUIREMENT**: Tests verify that Prometheus successfully scrapes the dummy target and ingests metrics. Specifically, tests query for dummy_up{job="dummy"} and expect it to exist with a recent timestamp. The dummy target at http://localhost:8000/metrics serves a 'dummy_up' metric (gauge with value 1), and Prometheus must be configured to scrape it correctly. All errors in the dummy job configuration must be fixed for Prometheus to successfully scrape and ingest this metric.

**Your task:**

1. Run `promtool check config /app/prometheus.yml` to identify syntactic config errors
2. Run `promtool check rules /app/rules/alerts.yml` to identify rule errors
3. Fix all schema and semantic issues in both configuration files (including semantic errors that promtool cannot detect)
4. Ensure the fixed config has ALL THREE jobs (prometheus, dummy, node) in scrape_configs
5. **MANDATORY STEP - CRITICAL FOR TEST PASSAGE**: Manually verify and fix ALL `relabel_configs` and `metric_relabel_configs` entries:
   - For EVERY entry with `action: replace`, `action: keep`, or `action: drop`, ensure it has a `source_labels` field
   - Check ALL THREE jobs: prometheus, dummy, and node
   - **THIS IS A STRICT TEST REQUIREMENT**: Tests will FAIL if ANY entry with action replace/keep/drop is missing source_labels. This is not optional - your solution will be rejected if this requirement is not met. You must manually inspect every single relabel_config and metric_relabel_config entry across all jobs.
6. Ensure the fixed config has ALL THREE jobs (prometheus, dummy, node) in scrape_configs. **CRITICAL**: The 'prometheus' job must be properly configured to scrape localhost:9090 (Prometheus self-monitoring). All errors in the prometheus job configuration must be fixed - tests verify that Prometheus successfully scrapes itself by checking for the prometheus_build_info{job="prometheus"} metric.
7. Start the dummy target as a persistent background daemon process. **CRITICAL**: The process must be detached from your terminal session and continue running after your commands complete. Tests verify that the process is running independently. 

   **Process Management Pattern**: To start a process as a persistent background daemon that survives terminal disconnection, you must combine multiple shell techniques:
   - Use `nohup` to prevent the process from receiving SIGHUP when the terminal closes
   - Redirect stdout and stderr (e.g., `> /dev/null 2>&1`) to prevent output from keeping the terminal attached
   - Use `&` at the end to run the process in the background
   - The complete pattern is: `nohup <command> > /dev/null 2>&1 &`
   
   Example pattern (not the exact command you need): `nohup <your_command_here> > /dev/null 2>&1 &`
   
   The process must persist after your command completes - if the process terminates when your session ends, tests will fail.

8. Start Prometheus as a persistent background daemon process with `--config.file=/app/prometheus.yml --storage.tsdb.path=/var/prometheus --web.listen-address=:9090`. **CRITICAL**: The process must be detached from your terminal session and continue running after your commands complete. Tests verify that the process is running independently.

   **Process Management Pattern**: Use the same pattern as step 7: `nohup <command> > /dev/null 2>&1 &`
   
   Example pattern (not the exact command you need): `nohup <your_prometheus_command_here> > /dev/null 2>&1 &`
   
   The process must persist after your command completes - if the process terminates when your session ends, tests will fail.
9. Wait for Prometheus to be ready: `curl http://localhost:9090/-/ready` must succeed
10. **CRITICAL**: Wait at least 30 seconds after Prometheus is ready for initial metric scraping and rule evaluation to complete
    - Tests verify actual metric ingestion, not just API availability
    - Tests verify that Prometheus is scraping itself (prometheus_build_info{job="prometheus"} metric must exist)
    - Tests verify relabel_configs and metric_relabel_configs are correctly applied (e.g., go_* metrics must be dropped from prometheus job)
    - Tests verify that Prometheus successfully scrapes the dummy target and ingests the dummy_up{job="dummy"} metric
    - Tests verify recording rules are evaluated and producing metrics

**Important:** Both services must remain active throughout the entire test execution, including time for scraping and rule evaluation. The processes must persist after your commands complete and be detached from the terminal session.

Valid relabel actions: replace, keep, drop, hashmod, labelmap, labeldrop, labelkeep
Valid duration units: ms, s, m, h, d, w, y
