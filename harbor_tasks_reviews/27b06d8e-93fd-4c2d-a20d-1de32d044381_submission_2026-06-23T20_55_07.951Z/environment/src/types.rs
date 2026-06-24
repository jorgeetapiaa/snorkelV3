use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs;

/// Workload I/O profile entry from io_profile.json.
#[derive(Debug, Deserialize, Clone)]
pub struct Workload {
    pub id: u64,
    pub name: String,
    pub syscall_rate_per_sec: u64,
    pub avg_syscall_cost_ns: u64,
    pub batch_size: u64,
    pub io_size_bytes: u64,
    pub bypass_mode: String,
    pub completion_rate_per_sec: u64,
}

/// Top-level input structure.
#[derive(Debug, Deserialize)]
pub struct IoProfile {
    pub workloads: Vec<Workload>,
}

/// Per-workload computed result.
#[derive(Debug, Clone, Serialize)]
pub struct WorkloadResult {
    pub id: u64,
    pub name: String,
    pub bypass_mode: String,
    pub kernel_overhead_ns: f64,
    pub bypass_overhead_ns: f64,
    pub reduction_ns: f64,
    pub reduction_percent: f64,
    pub diminishing_returns: bool,
}

/// Summary statistics.
#[derive(Debug, Clone, Serialize)]
pub struct ReportSummary {
    pub total_workloads: usize,
    pub avg_reduction_percent: f64,
    pub max_reduction_percent: f64,
    pub total_cpu_saved_ns: f64,
    pub best_workload: String,
    pub diminishing_count: usize,
    pub recommended_mode_per_workload: BTreeMap<String, String>,
}

/// Full output report.
#[derive(Debug, Clone, Serialize)]
pub struct BypassReport {
    pub workloads: Vec<WorkloadResult>,
    pub summary: ReportSummary,
}

/// Load workload profile from JSON file.
pub fn load_profile(path: &str) -> IoProfile {
    let content = fs::read_to_string(path).expect("Failed to read io_profile.json");
    serde_json::from_str(&content).expect("Failed to parse io_profile.json")
}
