#!/usr/bin/env bash
# Oracle for continuous-profiler-budget-allocator.
# Writes a Rust oracle into /app/task_file/src/main.rs, compiles it, runs it,
# then self-validates with model.py. Exits 1 if score < 0.79.
set -euo pipefail

export PATH="/root/.cargo/bin:${PATH}"
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi

cd /app/task_file

cat > /app/task_file/src/main.rs <<'RUST_EOF'
use std::collections::{HashMap, HashSet};
use std::fs::{File, OpenOptions};
use std::io::{BufRead, BufReader, Read, Write};

use serde::{Deserialize, Serialize};
use serde_json::Value;

#[derive(Debug, Deserialize, Clone)]
struct Service {
    service_id: String,
    workload_category: String,
    feature_weights: HashMap<String, f64>,
    activation_threshold: f64,
    base_drift_rate: f64,
    agent_cpu_cost: f64,
    storage_cost: f64,
    symbolication_cost: f64,
    performance_regression_gradient: f64,
    #[serde(default)]
    deployment_cohort: Option<String>,
}

#[derive(Debug, Deserialize, Clone)]
struct Sample {
    sample_id: String,
    dominant_category: String,
    is_regression_marker: bool,
    features: HashMap<String, f64>,
}

#[derive(Debug, Deserialize)]
struct TierSpec {
    #[allow(dead_code)] capacity: u32,
    workload_categories: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct ProfilerConfig {
    total_agent_cpu_overhead_budget: f64,
    total_profile_storage_budget: f64,
    total_symbolication_backend_budget: f64,
    profile_retention_tiers: HashMap<String, TierSpec>,
    #[allow(dead_code)] max_tier_utilization: f64,
    min_enabled_services: usize,
    #[allow(dead_code)] noise_suppression_floor: f64,
}

#[derive(Debug, Deserialize)]
struct ConflictPair {
    service_a: String,
    service_b: String,
}

#[derive(Debug, Deserialize)]
struct DeploymentCohort {
    #[allow(dead_code)] cohort_id: String,
    workload_category: String,
    service_ids: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct DebuggingReq {
    per_category_min_detection: HashMap<String, f64>,
    #[allow(dead_code)] max_background_rate: f64,
    #[allow(dead_code)] max_flamegraphs_per_run: u32,
    #[allow(dead_code)] min_categories_covered: u32,
}

#[derive(Debug, Serialize)]
struct Allocation<'a> {
    service_id: &'a str,
    enabled: bool,
    cpu_profile_sampling_hz: f64,
    stack_depth_resolution: f64,
    heap_profile_intensity: f64,
    sequence_id: u32,
    profile_retention_tier: &'a str,
}

fn severity(cat: &str) -> u32 {
    match cat {
        "hot_path_microservice" => 10,
        "database_engine" | "jit_compiled_runtime" => 9,
        "ml_inference_server" | "web_server" => 8,
        "native_compiled_binary" => 7,
        "gc_managed_runtime" => 6,
        "cpu_bound_service" => 5,
        "io_bound_service" => 4,
        "cold_path_batch" => 3,
        _ => 5,
    }
}

fn read_jsonl<T: for<'de> Deserialize<'de>>(path: &str) -> Vec<T> {
    let f = File::open(path).expect("open jsonl");
    let r = BufReader::new(f);
    let mut v = Vec::new();
    for line in r.lines() {
        let line = line.unwrap();
        if line.trim().is_empty() { continue; }
        v.push(serde_json::from_str(&line).expect("parse jsonl line"));
    }
    v
}

fn read_json<T: for<'de> Deserialize<'de>>(path: &str) -> T {
    let mut s = String::new();
    File::open(path).expect("open json").read_to_string(&mut s).unwrap();
    serde_json::from_str(&s).expect("parse json")
}

fn detection_at(s: &Service, samples: &[&Sample], hz: f64, tail: f64, heap: f64) -> f64 {
    let mut eff = hz.max(0.0).powf(0.6) * heap.max(0.0).powf(0.4);
    if heap < 0.40 {
        eff *= (1.0f64 - 3.0 * (0.40 - heap).powi(2)).max(0.0);
    } else if heap > 0.75 {
        eff *= (1.0f64 - 3.0 * (heap - 0.75).powi(2)).max(0.0);
    }
    if hz < 0.5 * s.performance_regression_gradient {
        eff *= 0.5;
    }
    let mul = 1.0 + 0.15 * (tail - 1.0);
    let thr = s.activation_threshold * tail;
    let mut hits = 0u32;
    for w in samples {
        let mut score = 0.0f64;
        let n = s.feature_weights.len() as f64;
        for (k, wt) in s.feature_weights.iter() {
            let fv = *w.features.get(k).unwrap_or(&0.0);
            score += fv * wt;
        }
        if n > 0.0 { score /= n; }
        let se = score * eff * mul;
        if se >= thr { hits += 1; }
    }
    if samples.is_empty() { 0.0 } else { hits as f64 / samples.len() as f64 }
}

fn main() -> std::io::Result<()> {
    let input_dir = "/app/task_file/input_data";
    let output_dir = "/app/task_file/output_data";

    let services: Vec<Service> = read_jsonl(&format!("{}/service_catalog.jsonl", input_dir));
    let samples: Vec<Sample> = read_jsonl(&format!("{}/flamegraph_benchmarks.jsonl", input_dir));
    let profiler: ProfilerConfig = read_json(&format!("{}/profiler_config.json", input_dir));
    let dbg: DebuggingReq = read_json(&format!("{}/debugging_requirements.json", input_dir));
    let cohorts: Vec<DeploymentCohort> = read_json(&format!("{}/deployment_cohorts.json", input_dir));
    let conflicts: Vec<ConflictPair> = read_json(&format!("{}/conflict_pairs.json", input_dir));

    let mut excl: HashMap<String, HashSet<String>> = HashMap::new();
    for p in &conflicts {
        excl.entry(p.service_a.clone()).or_insert_with(HashSet::new).insert(p.service_b.clone());
        excl.entry(p.service_b.clone()).or_insert_with(HashSet::new).insert(p.service_a.clone());
    }

    let mut reg_by_cat: HashMap<String, Vec<&Sample>> = HashMap::new();
    for w in &samples {
        if w.is_regression_marker {
            reg_by_cat.entry(w.dominant_category.clone()).or_insert_with(Vec::new).push(w);
        }
    }

    let svc_by_id: HashMap<String, &Service> = services.iter().map(|s| (s.service_id.clone(), s)).collect();

    let ideal_hz = |g: f64| (0.40 + 0.55 * g).clamp(0.35, 0.95);
    let ideal_heap = |cat: &str| -> f64 {
        match cat { "gc_managed_runtime" | "ml_inference_server" => 0.70, _ => 0.45 }
    };

    let mut values: Vec<(String, f64)> = Vec::new();
    for s in &services {
        let empty: Vec<&Sample> = Vec::new();
        let rs = reg_by_cat.get(&s.workload_category).unwrap_or(&empty);
        let hz = ideal_hz(s.performance_regression_gradient);
        let heap = ideal_heap(&s.workload_category);
        let det_rate = detection_at(s, rs, hz, 1.5, heap);
        let cost = s.agent_cpu_cost * hz + s.storage_cost * 1.5 + s.symbolication_cost * heap;
        let v = (severity(&s.workload_category) as f64) * det_rate / cost.max(0.1);
        values.push((s.service_id.clone(), v));
    }
    values.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());

    let mut cohort_ids: HashSet<String> = HashSet::new();
    for c in &cohorts {
        for sid in &c.service_ids { cohort_ids.insert(sid.clone()); }
    }

    let mut tier_for_cat: HashMap<String, String> = HashMap::new();
    for (tname, tspec) in &profiler.profile_retention_tiers {
        for cat in &tspec.workload_categories {
            tier_for_cat.insert(cat.clone(), tname.clone());
        }
    }

    let mut enabled: HashSet<String> = HashSet::new();
    let mut excluded: HashSet<String> = HashSet::new();
    // alloc stores (tail, hz, heap)
    let mut alloc: HashMap<String, (f64, f64, f64)> = HashMap::new();
    let mut used_cpu = 0.0f64;
    let mut used_sto = 0.0f64;
    let mut used_sym = 0.0f64;

    let headroom_cpu = profiler.total_agent_cpu_overhead_budget * 0.88;
    let headroom_sto = profiler.total_profile_storage_budget * 0.88;
    let headroom_sym = profiler.total_symbolication_backend_budget * 0.88;

    let try_add = |sid: &str,
                   tail: f64, hz: f64, heap: f64,
                   enabled: &mut HashSet<String>,
                   excluded: &mut HashSet<String>,
                   alloc: &mut HashMap<String, (f64,f64,f64)>,
                   used_cpu: &mut f64, used_sto: &mut f64, used_sym: &mut f64,
                   cap_cpu: f64, cap_sto: f64, cap_sym: f64,
                   sbi: &HashMap<String, &Service>,
                   excl: &HashMap<String, HashSet<String>>| -> bool {
        if enabled.contains(sid) || excluded.contains(sid) { return false; }
        let s = match sbi.get(sid) { Some(x) => *x, None => return false };
        let ni = *used_cpu + s.agent_cpu_cost * hz;
        let nc = *used_sto + s.storage_cost * tail;
        let nq = *used_sym + s.symbolication_cost * heap;
        if ni > cap_cpu || nc > cap_sto || nq > cap_sym { return false; }
        *used_cpu = ni; *used_sto = nc; *used_sym = nq;
        enabled.insert(sid.to_string());
        alloc.insert(sid.to_string(), (tail, hz, heap));
        if let Some(peers) = excl.get(sid) {
            for p in peers { excluded.insert(p.clone()); }
        }
        true
    };

    // Phase 1: cohort services first at tail=1.0 under 90% budgets
    for sid in cohort_ids.iter() {
        if let Some(s) = svc_by_id.get(sid) {
            let hz = ideal_hz(s.performance_regression_gradient);
            let heap = ideal_heap(&s.workload_category);
            try_add(sid, 1.0, hz, heap,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_cpu, &mut used_sto, &mut used_sym,
                    headroom_cpu * 1.02, headroom_sto, headroom_sym,
                    &svc_by_id, &excl);
        }
    }

    // Phase 2: greedy by value at tail=1.5 (noise floor); deployment_cohort cap 2
    for (sid, _) in &values {
        if let Some(s) = svc_by_id.get(sid) {
            let hz = ideal_hz(s.performance_regression_gradient);
            let heap = ideal_heap(&s.workload_category);
            if let Some(dc) = &s.deployment_cohort {
                let n_in_dc: usize = enabled.iter().filter(|en| {
                    svc_by_id.get(*en).and_then(|ee| ee.deployment_cohort.clone()) == Some(dc.clone())
                }).count();
                if n_in_dc >= 2 { continue; }
            }
            try_add(sid, 1.5, hz, heap,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_cpu, &mut used_sto, &mut used_sym,
                    headroom_cpu, headroom_sto, headroom_sym,
                    &svc_by_id, &excl);
        }
    }

    // Phase 3: per-category compliance fill — ascend by severity
    let mut cat_list: Vec<&String> = dbg.per_category_min_detection.keys().collect();
    cat_list.sort_by_key(|t| severity(t));
    for cat in cat_list {
        let cur: Vec<_> = enabled.iter().filter(|en| {
            svc_by_id.get(*en).map(|ee| &ee.workload_category == cat).unwrap_or(false)
        }).cloned().collect();
        if cur.len() >= 6 { continue; }

        let mut cands: Vec<&Service> = services.iter().filter(|s| {
            &s.workload_category == cat &&
            !enabled.contains(&s.service_id) &&
            !excluded.contains(&s.service_id)
        }).collect();
        cands.sort_by(|a, b| b.performance_regression_gradient.partial_cmp(&a.performance_regression_gradient).unwrap());

        let tail = if severity(cat) >= 7 { 1.5f64 } else { 1.2f64 };
        let want = if severity(cat) <= 5 { 5 } else { 4 };
        let mut added_this_cat = 0;
        for s in cands.iter() {
            if added_this_cat >= want { break; }
            let hz = ideal_hz(s.performance_regression_gradient);
            let heap = ideal_heap(&s.workload_category);
            if try_add(&s.service_id, tail, hz, heap,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_cpu, &mut used_sto, &mut used_sym,
                    profiler.total_agent_cpu_overhead_budget, profiler.total_profile_storage_budget, profiler.total_symbolication_backend_budget,
                    &svc_by_id, &excl) {
                added_this_cat += 1;
            }
        }
    }

    // Top up to min_enabled_services with cheapest at tail=1.5
    while enabled.len() < profiler.min_enabled_services {
        let mut added = false;
        let mut by_cheap: Vec<&Service> = services.iter().filter(|s| {
            !enabled.contains(&s.service_id) && !excluded.contains(&s.service_id)
        }).collect();
        by_cheap.sort_by(|a, b| a.agent_cpu_cost.partial_cmp(&b.agent_cpu_cost).unwrap());
        for s in by_cheap.iter() {
            let hz = ideal_hz(s.performance_regression_gradient);
            let heap = ideal_heap(&s.workload_category);
            if try_add(&s.service_id, 1.5, hz, heap,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_cpu, &mut used_sto, &mut used_sym,
                    profiler.total_agent_cpu_overhead_budget, profiler.total_profile_storage_budget, profiler.total_symbolication_backend_budget,
                    &svc_by_id, &excl) {
                added = true;
                break;
            }
        }
        if !added { break; }
    }

    // Sequence id order: cohort services first, then by value desc
    let mut seq_order: Vec<String> = Vec::new();
    for sid in cohort_ids.iter() {
        if enabled.contains(sid) { seq_order.push(sid.clone()); }
    }
    for (sid, _) in &values {
        if enabled.contains(sid) && !seq_order.contains(sid) {
            seq_order.push(sid.clone());
        }
    }
    let mut seq_map: HashMap<String, u32> = HashMap::new();
    for (i, sid) in seq_order.iter().enumerate() {
        seq_map.insert(sid.clone(), (i as u32) + 1);
    }

    let out_path = format!("{}/service_allocations.jsonl", output_dir);
    let mut f = OpenOptions::new().create(true).write(true).truncate(true).open(&out_path)?;
    let mut disabled_sid: u32 = 400;
    for s in &services {
        let (tail, hz, heap, en, sid) = if enabled.contains(&s.service_id) {
            let a = alloc.get(&s.service_id).copied().unwrap_or((1.5, 0.5, 0.5));
            let si = *seq_map.get(&s.service_id).unwrap_or(&1);
            (a.0, a.1, a.2, true, si)
        } else {
            disabled_sid += 1;
            if disabled_sid > 500 { disabled_sid = 500; }
            (1.0, 0.0, 0.0, false, disabled_sid)
        };
        let tier = tier_for_cat.get(&s.workload_category).map(|st| st.as_str()).unwrap_or("HOT_FLAME");
        let rec = Allocation {
            service_id: &s.service_id,
            enabled: en,
            cpu_profile_sampling_hz: (hz * 10000.0).round() / 10000.0,
            stack_depth_resolution: (tail * 10000.0).round() / 10000.0,
            heap_profile_intensity: (heap * 10000.0).round() / 10000.0,
            sequence_id: sid,
            profile_retention_tier: tier,
        };
        let s_out = serde_json::to_string(&rec).unwrap();
        writeln!(f, "{}", s_out)?;
    }

    let summary = serde_json::json!({
        "strategy": "pattern2_regression_gradient_scaled_greedy",
        "n_enabled_services": enabled.len(),
        "total_services": services.len(),
        "agent_cpu_utilization": used_cpu / profiler.total_agent_cpu_overhead_budget,
        "storage_utilization":   used_sto / profiler.total_profile_storage_budget,
        "symbolication_utilization": used_sym / profiler.total_symbolication_backend_budget,
    });
    let sum_path = format!("{}/allocation_summary.json", output_dir);
    let mut sf = File::create(&sum_path)?;
    sf.write_all(summary.to_string().as_bytes())?;

    let _ = Value::Null;
    Ok(())
}
RUST_EOF

cd /app/task_file
cargo build --release
./target/release/continuous-profiler-budget-allocator

# Self-validate using model.py
python3 - <<'PYEOF'
import json, sys
sys.path.insert(0, "/app/task_file/scripts")
from model import evaluate
result = evaluate("/app/task_file/input_data", "/app/task_file/output_data")
print(json.dumps(result, indent=2))
score = result.get("total_score", 0.0)
print(f"\nOracle total_score: {score}")
if score < 0.79:
    print(f"ERROR: oracle score {score} < 0.79 target", file=sys.stderr)
    sys.exit(1)
PYEOF
