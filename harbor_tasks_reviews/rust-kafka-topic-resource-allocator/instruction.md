Your team runs a large Kafka cluster serving 300 topics across 40 consumer groups. The cluster has 12 brokers, a fixed disk budget, and a compression CPU budget. Topics have varying throughput requirements, retention obligations, and SLA tiers. You need to produce a resource allocation configuration that maximises detection throughput, consumer lag compliance, and storage efficiency simultaneously.

Input data is at /app/task_file/input_data/. Inspect topics.jsonl, broker_config.json, consumer_groups.json, and compliance.json to understand the cluster's capacity limits, per-topic demands, and SLA requirements.

For each of the 300 topics write one JSON line to /app/task_file/output_data/topic_configurations.jsonl with fields: topic_id, partition_count (integer 1–64), replication_factor (integer 1–5, must not exceed broker_count), retention_bytes_gb (float 0.1–500.0), compression_type (one of NONE, SNAPPY, LZ4, ZSTD), and priority_tier (one of CRITICAL, HIGH, MEDIUM, LOW). Also write /app/task_file/output_data/allocation_summary.json with fields total_topics, total_partitions, critical_topics_count, and total_disk_gb.

Hard constraints:
- Total (retention_bytes_gb × replication_factor) must not exceed 110% of total_disk_budget_gb
- Total partition_count must not exceed broker_count × max_partitions_per_broker
- CRITICAL consumer group topics must have replication_factor >= 2
- Use at least 3 distinct compression types, at least 2 distinct replication factors, and all four priority tiers
- partition_count must vary meaningfully across topics
- CRITICAL and HIGH consumer group topics should use compression (SNAPPY, LZ4, or ZSTD): at most 5% of CRITICAL+HIGH topics may have compression_type="NONE" — production throughput tiers require compression, and exceeding this ratio triggers a heavy test-time penalty
- priority_tier must align with consumer_group_tier: at most 5% of CRITICAL consumer-group topics may have priority_tier != "CRITICAL" (the remaining CRITICAL, HIGH, MEDIUM, LOW groups should likewise map to matching priority_tiers) — exceeding this ratio triggers a heavy test-time penalty
- CRITICAL and HIGH topics must have retention_bytes_gb large enough to sustain at least 78% of each topic's retention_days_required at its individual producer_rate_mbps — retention must be calibrated per topic, not assigned uniformly by tier; derive the per-topic calculation from model.py's retention formula
- Cluster disk_utilization (total retention × replication_factor ÷ total_disk_budget_gb) must be at least 0.50 — a plan that under-provisions retention overall is penalised even when individual topic retention passes

The scoring model at /app/task_file/scripts/model.py evaluates throughput capacity, consumer lag SLA compliance, resource efficiency, retention coverage, and partition load balance. Decisions must be informed by per-topic data — uniform defaults score poorly. The plan must achieve total_score >= 0.78, throughput_score >= 0.40, and lag_compliance_score >= 0.40. Test scoring is stricter than model.py — build in margin. Do not modify any input files or model.py.
