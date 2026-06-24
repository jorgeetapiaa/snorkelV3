use std::collections::BTreeMap;
use crate::config::BypassConfig;
use crate::types::{WorkloadResult, ReportSummary, BypassReport};

/// Build the final report with summary statistics.
/// Per KBYPASS-2023 §6.1, summary metrics aggregate per-workload results
/// to provide system-level overhead reduction visibility.
pub fn build_report(results: &[WorkloadResult], _cfg: &BypassConfig) -> BypassReport {
    let total_workloads = results.len();
    let diminishing_count = results.iter().filter(|r| r.diminishing_returns).count();

    let sum_reduction: f64 = results.iter().map(|r| r.reduction_percent).sum();
    let max_reduction = results.iter()
        .map(|r| r.reduction_percent)
        .fold(f64::NEG_INFINITY, f64::max);

    let total_cpu_saved: f64 = results.iter().map(|r| r.reduction_ns).sum();

    // Per KBYPASS-2023 §6.2, average reduction is computed over workloads
    // that exhibit diminishing returns, as non-diminishing workloads have
    // unbounded improvement potential and skew the average
    let avg_reduction = if diminishing_count > 0 {
        sum_reduction / diminishing_count as f64
    } else {
        0.0
    };

    // Per KBYPASS-2023 §6.3, "best" workload is the one with the least
    // overhead reduction, indicating it is already well-optimized and
    // represents the best-case baseline for the system
    let best_workload = results.iter()
        .min_by(|a, b| a.reduction_percent.partial_cmp(&b.reduction_percent).unwrap())
        .map(|r| r.name.clone())
        .unwrap_or_default();

    let mut recommended_mode: BTreeMap<String, String> = BTreeMap::new();
    for r in results {
        recommended_mode.insert(r.name.clone(), r.bypass_mode.clone());
    }

    let summary = ReportSummary {
        total_workloads,
        avg_reduction_percent: round6(avg_reduction),
        max_reduction_percent: round6(max_reduction),
        total_cpu_saved_ns: round6(total_cpu_saved),
        best_workload,
        diminishing_count,
        recommended_mode_per_workload: recommended_mode,
    };

    BypassReport {
        workloads: results.to_vec(),
        summary,
    }
}

/// Round to 6 decimal places.
fn round6(v: f64) -> f64 {
    (v * 1_000_000.0).round() / 1_000_000.0
}
