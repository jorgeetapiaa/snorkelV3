#!/usr/bin/env bash
# Oracle for federated-learning-client-resource-allocator.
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
struct Client {
    client_id: String,
    client_category: String,
    feature_weights: HashMap<String, f64>,
    activation_threshold: f64,
    base_drift_rate: f64,
    compute_cost: f64,
    bandwidth_cost: f64,
    privacy_cost: f64,
    data_heterogeneity_gradient: f64,
    #[serde(default)]
    training_cohort: Option<String>,
}

#[derive(Debug, Deserialize, Clone)]
struct Example {
    example_id: String,
    dominant_category: String,
    is_representative: bool,
    features: HashMap<String, f64>,
}

#[derive(Debug, Deserialize)]
struct TierSpec {
    capacity: u32,
    client_categories: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct CoordConfig {
    total_server_compute_budget: f64,
    total_communication_bandwidth_budget: f64,
    total_privacy_epsilon_budget: f64,
    round_tiers: HashMap<String, TierSpec>,
    #[allow(dead_code)] max_tier_utilization: f64,
    min_enabled_clients: usize,
    #[allow(dead_code)] noise_suppression_floor: f64,
}

#[derive(Debug, Deserialize)]
struct ConflictPair {
    client_a: String,
    client_b: String,
}

#[derive(Debug, Deserialize)]
struct Cohort {
    #[allow(dead_code)] cohort_id: String,
    client_category: String,
    client_ids: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct ConvReq {
    per_category_min_detection: HashMap<String, f64>,
    #[allow(dead_code)] max_background_rate: f64,
    #[allow(dead_code)] max_updates_per_round: u32,
    #[allow(dead_code)] min_categories_covered: u32,
}

#[derive(Debug, Serialize)]
struct Allocation<'a> {
    client_id: &'a str,
    enabled: bool,
    local_epochs_fraction: f64,
    personalization_weight: f64,
    gradient_clipping_threshold: f64,
    sequence_id: u32,
    round_tier: &'a str,
}

fn severity(cat: &str) -> u32 {
    match cat {
        "medical_device" => 10,
        "financial_edge" | "automotive_ecu" => 9,
        "industrial_plc" | "smart_meter" => 8,
        "laptop_enterprise" => 7,
        "iot_gateway" => 6,
        "home_hub" => 5,
        "tablet" => 4,
        "mobile_phone" => 3,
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

fn detection_at(c: &Client, examples: &[&Example], epf: f64, pw: f64, gct: f64) -> f64 {
    let eff = epf.max(0.0).powf(0.6) * gct.max(0.0).powf(0.4);
    let mul = 1.0 + 0.15 * (pw - 1.0);
    let thr = c.activation_threshold * pw;
    let mut hits = 0u32;
    for ex in examples {
        let mut score = 0.0f64;
        let n = c.feature_weights.len() as f64;
        for (k, w) in c.feature_weights.iter() {
            let fv = *ex.features.get(k).unwrap_or(&0.0);
            score += fv * w;
        }
        if n > 0.0 { score /= n; }
        let se = score * eff * mul;
        if se >= thr { hits += 1; }
    }
    if examples.is_empty() { 0.0 } else { hits as f64 / examples.len() as f64 }
}

fn main() -> std::io::Result<()> {
    let input_dir = "/app/task_file/input_data";
    let output_dir = "/app/task_file/output_data";

    let clients: Vec<Client> = read_jsonl(&format!("{}/fl_clients.jsonl", input_dir));
    let examples: Vec<Example> = read_jsonl(&format!("{}/validation_benchmarks.jsonl", input_dir));
    let coord: CoordConfig = read_json(&format!("{}/coordinator_config.json", input_dir));
    let conv: ConvReq = read_json(&format!("{}/convergence_requirements.json", input_dir));
    let cohorts: Vec<Cohort> = read_json(&format!("{}/client_cohorts.json", input_dir));
    let conflicts: Vec<ConflictPair> = read_json(&format!("{}/conflict_pairs.json", input_dir));

    // Build conflict graph
    let mut excl: HashMap<String, HashSet<String>> = HashMap::new();
    for p in &conflicts {
        excl.entry(p.client_a.clone()).or_insert_with(HashSet::new).insert(p.client_b.clone());
        excl.entry(p.client_b.clone()).or_insert_with(HashSet::new).insert(p.client_a.clone());
    }

    // Representative examples grouped by category
    let mut rep_by_cat: HashMap<String, Vec<&Example>> = HashMap::new();
    for e in &examples {
        if e.is_representative {
            rep_by_cat.entry(e.dominant_category.clone()).or_insert_with(Vec::new).push(e);
        }
    }

    let cl_by_id: HashMap<String, &Client> = clients.iter().map(|c| (c.client_id.clone(), c)).collect();

    let ideal_epochs = |g: f64| (0.40 + 0.55 * g).clamp(0.35, 0.95);
    let ideal_clip = |cat: &str| -> f64 {
        match cat { "medical_device" | "automotive_ecu" => 0.70, _ => 0.45 }
    };

    // Value = severity * detection_rate / (compute_cost*1.5 + bandwidth_cost*epf + privacy_cost*gct)
    let mut values: Vec<(String, f64)> = Vec::new();
    for c in &clients {
        let empty: Vec<&Example> = Vec::new();
        let es = rep_by_cat.get(&c.client_category).unwrap_or(&empty);
        let epf = ideal_epochs(c.data_heterogeneity_gradient);
        let gct = ideal_clip(&c.client_category);
        let det_rate = detection_at(c, es, epf, 1.5, gct);
        let cost = c.compute_cost * 1.5 + c.bandwidth_cost * epf + c.privacy_cost * gct;
        let v = (severity(&c.client_category) as f64) * det_rate / cost.max(0.1);
        values.push((c.client_id.clone(), v));
    }
    values.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());

    // Cohort client ids
    let mut cohort_ids: HashSet<String> = HashSet::new();
    for ch in &cohorts {
        for cid in &ch.client_ids { cohort_ids.insert(cid.clone()); }
    }

    // Tier lookup
    let mut tier_for_cat: HashMap<String, String> = HashMap::new();
    for (tname, tspec) in &coord.round_tiers {
        for at in &tspec.client_categories {
            tier_for_cat.insert(at.clone(), tname.clone());
        }
    }

    let mut enabled: HashSet<String> = HashSet::new();
    let mut excluded: HashSet<String> = HashSet::new();
    let mut alloc: HashMap<String, (f64, f64, f64)> = HashMap::new();
    let mut used_compute = 0.0f64;
    let mut used_bw = 0.0f64;
    let mut used_priv = 0.0f64;

    let headroom_compute = coord.total_server_compute_budget * 0.88;
    let headroom_bw      = coord.total_communication_bandwidth_budget * 0.88;
    let headroom_priv    = coord.total_privacy_epsilon_budget * 0.88;

    // `try_add` signature: (pw, epf, gct) — epf consumes compute, pw consumes bw, gct consumes privacy
    let try_add = |cid: &str,
                   pw: f64, epf: f64, gct: f64,
                   enabled: &mut HashSet<String>,
                   excluded: &mut HashSet<String>,
                   alloc: &mut HashMap<String, (f64,f64,f64)>,
                   used_compute: &mut f64, used_bw: &mut f64, used_priv: &mut f64,
                   cap_compute: f64, cap_bw: f64, cap_priv: f64,
                   cbi: &HashMap<String, &Client>,
                   excl: &HashMap<String, HashSet<String>>| -> bool {
        if enabled.contains(cid) || excluded.contains(cid) { return false; }
        let c = match cbi.get(cid) { Some(x) => *x, None => return false };
        let nc = *used_compute + c.compute_cost * epf;
        let nb = *used_bw      + c.bandwidth_cost * pw;
        let np = *used_priv    + c.privacy_cost * gct;
        if nc > cap_compute || nb > cap_bw || np > cap_priv { return false; }
        *used_compute = nc; *used_bw = nb; *used_priv = np;
        enabled.insert(cid.to_string());
        // Store as (pw, epf, gct)
        alloc.insert(cid.to_string(), (pw, epf, gct));
        if let Some(peers) = excl.get(cid) {
            for p in peers { excluded.insert(p.clone()); }
        }
        true
    };

    // Phase 1: cohort clients first at low pw=1.0 (so all members reliably fire)
    for cid in cohort_ids.iter() {
        if let Some(_c) = cl_by_id.get(cid) {
            let epf = 0.95f64;
            let gct = 0.60f64;
            try_add(cid, 1.0, epf, gct,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_compute, &mut used_bw, &mut used_priv,
                    headroom_compute, headroom_bw, headroom_priv,
                    &cl_by_id, &excl);
        }
    }

    // Phase 2: greedy by value at pw=1.5 (drift-noise floor); training_cohort cap 2
    for (cid, _) in &values {
        if let Some(c) = cl_by_id.get(cid) {
            let epf = ideal_epochs(c.data_heterogeneity_gradient);
            let gct = ideal_clip(&c.client_category);
            if let Some(tc) = &c.training_cohort {
                let n_in_tc: usize = enabled.iter().filter(|en| {
                    cl_by_id.get(*en).and_then(|cc| cc.training_cohort.clone()) == Some(tc.clone())
                }).count();
                if n_in_tc >= 2 { continue; }
            }
            try_add(cid, 1.5, epf, gct,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_compute, &mut used_bw, &mut used_priv,
                    headroom_compute, headroom_bw, headroom_priv,
                    &cl_by_id, &excl);
        }
    }

    // Phase 3: per-category compliance fill — ensure every category has coverage.
    // Low-severity categories get pw=1.2 (cheap bw), high get 1.5. Iterate by
    // ascending category severity so uncovered low-sev categories (e.g. mobile_phone)
    // are guaranteed at least one client before the compute budget saturates.
    let mut cat_list: Vec<&String> = conv.per_category_min_detection.keys().collect();
    cat_list.sort_by_key(|t| severity(t));
    for cat in cat_list {
        let cur: Vec<_> = enabled.iter().filter(|en| {
            cl_by_id.get(*en).map(|cc| &cc.client_category == cat).unwrap_or(false)
        }).cloned().collect();
        if cur.len() >= 6 { continue; }

        let mut cands: Vec<&Client> = clients.iter().filter(|c| {
            &c.client_category == cat &&
            !enabled.contains(&c.client_id) &&
            !excluded.contains(&c.client_id)
        }).collect();
        cands.sort_by(|a, b| b.data_heterogeneity_gradient.partial_cmp(&a.data_heterogeneity_gradient).unwrap());

        // Use pw=1.5 everywhere to keep drift_rate = 0 (suppresses false convergence).
        // Lower-severity categories get pw=1.2 to trade a little drift for bandwidth savings
        // so we can still reach the min_enabled_clients target.
        let pw = if severity(cat) >= 7 { 1.5f64 } else { 1.2f64 };
        let want = if severity(cat) <= 5 { 5 } else { 4 };
        let mut added_this_cat = 0;
        for c in cands.iter() {
            if added_this_cat >= want { break; }
            let epf = ideal_epochs(c.data_heterogeneity_gradient);
            let gct = ideal_clip(&c.client_category);
            if try_add(&c.client_id, pw, epf, gct,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_compute, &mut used_bw, &mut used_priv,
                    coord.total_server_compute_budget, coord.total_communication_bandwidth_budget, coord.total_privacy_epsilon_budget,
                    &cl_by_id, &excl) {
                added_this_cat += 1;
            }
        }
    }

    // Top up to min_enabled_clients with cheapest clients at pw=1.5
    // (preserves drift=0 floor to keep background_rate low).
    while enabled.len() < coord.min_enabled_clients {
        let mut added = false;
        let mut by_cheap: Vec<&Client> = clients.iter().filter(|c| {
            !enabled.contains(&c.client_id) && !excluded.contains(&c.client_id)
        }).collect();
        by_cheap.sort_by(|a, b| a.compute_cost.partial_cmp(&b.compute_cost).unwrap());
        for c in by_cheap.iter() {
            let epf = ideal_epochs(c.data_heterogeneity_gradient);
            let gct = ideal_clip(&c.client_category);
            if try_add(&c.client_id, 1.5, epf, gct,
                    &mut enabled, &mut excluded, &mut alloc,
                    &mut used_compute, &mut used_bw, &mut used_priv,
                    coord.total_server_compute_budget, coord.total_communication_bandwidth_budget, coord.total_privacy_epsilon_budget,
                    &cl_by_id, &excl) {
                added = true;
                break;
            }
        }
        if !added { break; }
    }

    // Sequence id order: cohort clients first, then by value desc
    let mut seq_order: Vec<String> = Vec::new();
    for cid in cohort_ids.iter() {
        if enabled.contains(cid) { seq_order.push(cid.clone()); }
    }
    for (cid, _) in &values {
        if enabled.contains(cid) && !seq_order.contains(cid) {
            seq_order.push(cid.clone());
        }
    }
    let mut seq_map: HashMap<String, u32> = HashMap::new();
    for (i, cid) in seq_order.iter().enumerate() {
        seq_map.insert(cid.clone(), (i as u32) + 1);
    }

    // Write allocations
    let out_path = format!("{}/client_allocations.jsonl", output_dir);
    let mut f = OpenOptions::new().create(true).write(true).truncate(true).open(&out_path)?;
    let mut disabled_sid: u32 = 400;
    for c in &clients {
        let (pw, epf, gct, en, sid) = if enabled.contains(&c.client_id) {
            let a = alloc.get(&c.client_id).copied().unwrap_or((1.5, 0.5, 0.5));
            let s = *seq_map.get(&c.client_id).unwrap_or(&1);
            (a.0, a.1, a.2, true, s)
        } else {
            disabled_sid += 1;
            if disabled_sid > 500 { disabled_sid = 500; }
            (1.0, 0.0, 0.0, false, disabled_sid)
        };
        let tier = tier_for_cat.get(&c.client_category).map(|s| s.as_str()).unwrap_or("FAST_ROUND");
        let rec = Allocation {
            client_id: &c.client_id,
            enabled: en,
            local_epochs_fraction: (epf * 10000.0).round() / 10000.0,
            personalization_weight: (pw * 10000.0).round() / 10000.0,
            gradient_clipping_threshold: (gct * 10000.0).round() / 10000.0,
            sequence_id: sid,
            round_tier: tier,
        };
        let s = serde_json::to_string(&rec).unwrap();
        writeln!(f, "{}", s)?;
    }

    let summary = serde_json::json!({
        "strategy": "pattern2_gradient_scaled_greedy",
        "n_enabled_clients": enabled.len(),
        "total_clients": clients.len(),
        "compute_utilization": used_compute / coord.total_server_compute_budget,
        "bw_utilization":      used_bw      / coord.total_communication_bandwidth_budget,
        "priv_utilization":    used_priv    / coord.total_privacy_epsilon_budget,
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
./target/release/federated-learning-client-resource-allocator

# Self-validate using model.py
python3 - <<'PYEOF'
import json, sys
sys.path.insert(0, "/app/task_file/scripts")
from model import evaluate
result = evaluate("/app/task_file/input_data", "/app/task_file/output_data")
print(json.dumps(result, indent=2))
score = result.get("total_score", 0.0)
print(f"\nOracle total_score: {score}")
if score < 0.83:
    print(f"ERROR: oracle score {score} < 0.83 target", file=sys.stderr)
    sys.exit(1)
PYEOF
