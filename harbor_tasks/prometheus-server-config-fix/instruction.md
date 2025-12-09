A Prometheus server fails to start due to schema and semantic errors in its configuration files.

Location: /app/prometheus.yml
Rules file: /app/rules/alerts.yml
Dummy target: /app/dummy_target.py (serves metrics on port 8000)

The main configuration has these types of problems:

1. YAML structural issues (incorrect indentation hierarchy - evaluation_interval, alerting section)
2. Duplicate configuration keys causing data loss (multiple scrape_configs: keys must be merged into one)
3. Invalid relabel_configs (typos in action names, missing required source_labels field for replace/keep/drop actions)
4. Invalid metric_relabel_configs (typos in action names, missing required source_labels field for replace/keep/drop actions)
5. Incorrect external_labels format (should be a map, not a list)
6. Invalid boolean values (honor_labels: yes should be honor_labels: true)

The alerting rules file (/app/rules/alerts.yml) has these problems:

1. Missing required 'expr' field in alert definitions
2. Invalid duration formats (5minutes, 10mins instead of 5m, 10m)
3. Labels defined as a list instead of a map
4. Recording rules using wrong key names ('expression', 'experssion' instead of 'expr')

Note: The files have NO encoding issues (no BOM, no tabs). All problems are
schema/semantic errors that promtool will report.

Requirements:

- Must have exactly ONE scrape_configs: key at root level
- evaluation_interval must be directly under the global section
- external_labels must be a key-value map (not a list) containing 'env' and 'team' keys
- If scrape_timeout is specified in a job, it must be less than or equal to the global scrape_interval
- All relabel actions in both relabel_configs and metric_relabel_configs must be valid: replace, keep, drop, hashmod, labelmap, labeldrop, labelkeep
- **CRITICAL: Every relabel_config and metric_relabel_config entry with action 'replace', 'keep', or 'drop' MUST include a 'source_labels' field.** This is a required field for these actions. For example, a valid relabel_config with action 'replace' must have this structure:
  ```yaml
  relabel_configs:
    - source_labels: [__address__]
      action: replace
      target_label: instance
  ```
  Without the `source_labels` field, the configuration will be invalid. Check ALL relabel_configs and metric_relabel_configs entries - if any have action 'replace', 'keep', or 'drop', they must include `source_labels`.
- All alerts must have an 'expr' field
- Duration values must use valid format (e.g., 5m, 1h, 30s)
- Recording rules must use 'expr' not 'expression'
- The dummy target at http://localhost:8000/metrics serves a 'dummy_up' metric that must be scrapable
- The rules file contains four alerts (HighMemoryUsage, TargetDown, SlowScrape, HighCPUUsage) that must all be fixed and loadable
- The rules file contains three recording rules (job:up:sum, instance:node_cpu:avg_rate5m, instance:node_memory:usage) that must all use 'expr'
- Prometheus API endpoints (/api/v1/targets, /api/v1/rules) must be functional after startup

Your task:

1. Run `promtool check config /app/prometheus.yml` to identify config errors
2. Run `promtool check rules /app/rules/alerts.yml` to identify rule errors
3. Fix all schema and semantic issues in both configuration files
   - **Important:** When fixing relabel_configs and metric_relabel_configs, ensure that every entry with action 'replace', 'keep', or 'drop' includes the required 'source_labels' field. Review ALL entries in both relabel_configs and metric_relabel_configs across all jobs.
4. Ensure the fixed config has ALL THREE jobs (prometheus, dummy, node) in scrape_configs
5. Start the dummy target as a background daemon process. The process must be detached from your terminal session and continue running after your commands complete. Use appropriate shell techniques to ensure the process persists independently (e.g., redirect output and detach from the controlling terminal).
6. Start Prometheus as a background daemon process with `--config.file=/app/prometheus.yml --storage.tsdb.path=/var/prometheus --web.listen-address=:9090`. The process must be detached from your terminal session and continue running after your commands complete. Use appropriate shell techniques to ensure the process persists independently (e.g., redirect output and detach from the controlling terminal).
7. Wait a few seconds for services to initialize, then verify Prometheus server is ready: `curl http://localhost:9090/-/ready` must succeed

Valid relabel actions: replace, keep, drop, hashmod, labelmap, labeldrop, labelkeep
Valid duration units: ms, s, m, h, d, w, y
