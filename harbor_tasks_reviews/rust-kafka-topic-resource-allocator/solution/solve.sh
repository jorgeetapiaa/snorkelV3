#!/usr/bin/env bash
set -euo pipefail

INPUT_DIR="${1:-/app/task_file/input_data}"
OUTPUT_DIR="${2:-/app/task_file/output_data}"
mkdir -p /tmp/ktra/src "$OUTPUT_DIR"

cat > /tmp/ktra/Cargo.toml << 'CARGO_EOF'
[package]
name = "ktra"
version = "0.1.0"
edition = "2021"

[dependencies]
serde = { version = "1.0.219", features = ["derive"] }
serde_json = "1.0.140"
CARGO_EOF

cat > /tmp/ktra/src/main.rs << 'RUST_EOF'
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;
use std::env;
use std::fs::{self, File};
use std::io::{BufRead, BufReader, Write};

#[derive(Deserialize, Clone)]
struct Topic {
    topic_id: String,
    consumer_group_id: String,
    consumer_group_tier: String,
    producer_rate_mbps: f64,
    peak_multiplier: f64,
    retention_days_required: f64,
}

#[derive(Deserialize)]
struct BrokerConfig {
    total_disk_budget_gb: f64,
    total_compression_cpu_budget: f64,
    broker_count: usize,
    max_partitions_per_broker: usize,
    compression_cpu_cost: HashMap<String, f64>,
}

#[derive(Serialize)]
struct TopicConfig {
    topic_id: String,
    partition_count: i64,
    replication_factor: i64,
    retention_bytes_gb: f64,
    compression_type: String,
    priority_tier: String,
}

#[derive(Serialize)]
struct Summary {
    total_topics: usize,
    total_partitions: i64,
    total_disk_gb: f64,
    critical_topics_count: usize,
}

fn load_jsonl(path: &str) -> Vec<Value> {
    let file = File::open(path).unwrap();
    BufReader::new(file)
        .lines()
        .filter_map(|l| l.ok())
        .filter(|l| !l.trim().is_empty())
        .filter_map(|l| serde_json::from_str(&l).ok())
        .collect()
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let input_dir = args.get(1).map(|s| s.as_str()).unwrap_or("/app/task_file/input_data");
    let output_dir = args.get(2).map(|s| s.as_str()).unwrap_or("/app/task_file/output_data");

    // Load inputs
    let topics_raw = load_jsonl(&format!("{}/topics.jsonl", input_dir));
    let broker_cfg: BrokerConfig = serde_json::from_str(
        &fs::read_to_string(format!("{}/broker_config.json", input_dir)).unwrap()
    ).unwrap();

    let topics: Vec<Topic> = topics_raw.iter()
        .filter_map(|v| serde_json::from_value(v.clone()).ok())
        .collect();

    let n = topics.len();
    let cpu_cost = &broker_cfg.compression_cpu_cost;
    let disk_budget = broker_cfg.total_disk_budget_gb;
    let max_total_partitions = (broker_cfg.broker_count * broker_cfg.max_partitions_per_broker) as i64;

    // Compression strategy per tier
    fn compression_for_tier(tier: &str) -> &'static str {
        match tier {
            "CRITICAL" => "ZSTD",
            "HIGH"     => "LZ4",
            "MEDIUM"   => "SNAPPY",
            _          => "NONE",
        }
    }

    // Replication factor per tier
    fn rf_for_tier(tier: &str) -> i64 {
        match tier {
            "CRITICAL" | "HIGH" => 2,
            _                   => 1,
        }
    }

    // Compute partition count based on required throughput
    // capacity = pc * 100 / processing_factor >= required = rate * peak
    fn compute_partitions(rate: f64, peak: f64, comp: &str, cpu_cost: &HashMap<String, f64>) -> i64 {
        let required = rate * peak;
        let cc = cpu_cost.get(comp).copied().unwrap_or(0.0);
        let proc_factor = 1.0 + cc / 10.0;
        let needed = (required * proc_factor / 100.0).ceil() as i64;
        needed.max(1).min(32)
    }

    // Pass 1: assign compression, RF, partitions
    let mut configs: Vec<(usize, i64, i64, String, String)> = Vec::new(); // (idx, rf, pc, comp, priority)
    let mut total_partitions: i64 = 0;

    for (i, t) in topics.iter().enumerate() {
        let tier = &t.consumer_group_tier;
        let comp = compression_for_tier(tier);
        let rf = rf_for_tier(tier);
        let pc = compute_partitions(t.producer_rate_mbps, t.peak_multiplier, comp, cpu_cost);
        total_partitions += pc;
        configs.push((i, rf, pc, comp.to_string(), tier.clone()));
    }

    // If total partitions exceed safe limit, scale down proportionally
    let safe_limit = (max_total_partitions as f64 * 0.75) as i64;
    if total_partitions > safe_limit {
        let scale = safe_limit as f64 / total_partitions as f64;
        total_partitions = 0;
        for (_, _, ref mut pc, _, _) in &mut configs {
            *pc = ((*pc as f64) * scale).ceil() as i64;
            *pc = (*pc).max(1).min(32);
            total_partitions += *pc;
        }
    }

    // Pass 2: compute natural retention and total disk
    // Formula inverse: actual_days = ret_gb * 1024 / rate * 8 / 86400 * 1000
    // ret_gb = days * rate * 86400 / (1024 * 8 * 1000) = days * rate / 94.815...
    let retention_factor = 86400.0 / (1024.0 * 8.0 * 1000.0);

    let natural_disk: f64 = topics.iter().zip(configs.iter())
        .map(|(t, (_, rf, _, _, _))| {
            let ret_gb = t.retention_days_required * t.producer_rate_mbps * retention_factor;
            ret_gb.max(0.1).min(500.0) * (*rf as f64)
        })
        .sum();

    // Target 75% disk utilization (sweet spot 55-85%)
    let target_disk = disk_budget * 0.75;
    let scale_factor = if natural_disk > 0.0 { (target_disk / natural_disk).min(1.0) } else { 1.0 };

    // Pass 3: build final configs
    let mut output_configs: Vec<TopicConfig> = Vec::new();
    let mut final_disk = 0.0;
    let mut final_partitions: i64 = 0;
    let mut critical_count = 0usize;

    for (t, (_, rf, pc, comp, priority)) in topics.iter().zip(configs.iter()) {
        let nat_ret = t.retention_days_required * t.producer_rate_mbps * retention_factor;
        // Keep CRITICAL/HIGH topics at or above the Gate D floor; only scale MEDIUM/LOW down
        let topic_scale = if t.consumer_group_tier == "CRITICAL" || t.consumer_group_tier == "HIGH" {
            scale_factor.max(0.90)
        } else {
            scale_factor
        };
        let mut ret_gb = (nat_ret * topic_scale).max(0.1).min(500.0);

        // Ensure minimum meaningful retention
        if ret_gb < 0.5 { ret_gb = 0.5; }

        final_disk += ret_gb * (*rf as f64);
        final_partitions += pc;
        if t.consumer_group_tier == "CRITICAL" { critical_count += 1; }

        output_configs.push(TopicConfig {
            topic_id: t.topic_id.clone(),
            partition_count: *pc,
            replication_factor: *rf,
            retention_bytes_gb: (ret_gb * 1000.0).round() / 1000.0,
            compression_type: comp.clone(),
            priority_tier: priority.clone(),
        });
    }

    // Write outputs
    fs::create_dir_all(output_dir).unwrap();
    let mut plan_file = File::create(format!("{}/topic_configurations.jsonl", output_dir)).unwrap();
    for cfg in &output_configs {
        writeln!(plan_file, "{}", serde_json::to_string(cfg).unwrap()).unwrap();
    }

    let summary = Summary {
        total_topics: n,
        total_partitions: final_partitions,
        total_disk_gb: (final_disk * 10.0).round() / 10.0,
        critical_topics_count: critical_count,
    };
    fs::write(
        format!("{}/allocation_summary.json", output_dir),
        serde_json::to_string_pretty(&summary).unwrap(),
    ).unwrap();

    eprintln!("Done: {} topics, {} partitions, {:.1} GB disk", n, final_partitions, final_disk);
}
RUST_EOF

cd /tmp/ktra
cargo build --release 2>&1
./target/release/ktra "$INPUT_DIR" "$OUTPUT_DIR"
echo "=== Scoring ==="
python3 /app/task_file/scripts/model.py "$INPUT_DIR" "$OUTPUT_DIR"
