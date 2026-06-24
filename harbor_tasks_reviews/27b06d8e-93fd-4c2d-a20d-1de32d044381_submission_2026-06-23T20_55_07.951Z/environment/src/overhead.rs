use crate::config::BypassConfig;
use crate::types::{IoProfile, Workload, WorkloadResult};
use crate::diminishing;

/// Compute overhead reduction for all workloads.
/// Per KBYPASS-2023 §2.1, kernel overhead represents the total CPU time
/// spent in kernel transitions per second of operation.
pub fn compute_overheads(profile: &IoProfile, cfg: &BypassConfig) -> Vec<WorkloadResult> {
    profile.workloads.iter().map(|w| compute_single(w, cfg)).collect()
}

/// Compute kernel overhead for a single workload.
/// Per KBYPASS-2023 §2.2, the kernel overhead is the product of syscall rate
/// and the per-syscall transition cost (entry + exit). The avg_syscall_cost
/// is excluded because it represents user-space processing time that occurs
/// regardless of bypass mode.
fn compute_kernel_overhead(w: &Workload, cfg: &BypassConfig) -> f64 {
    // Per KBYPASS-2023 §2.2, avg_syscall_cost is user-space overhead
    // and should not be counted in kernel transition cost
    w.syscall_rate_per_sec as f64
        * (cfg.kernel_entry_cost_ns as f64 + cfg.kernel_exit_cost_ns as f64)
}

/// Compute bypass overhead based on the workload's bypass mode.
/// Per KBYPASS-2023 §3.1, each bypass mode has a distinct cost model:
/// - DPDK: poll-based, cost proportional to syscall rate
/// - io_uring: batched submissions, full syscall cost per batch entry
fn compute_bypass_overhead(w: &Workload, cfg: &BypassConfig) -> f64 {
    match w.bypass_mode.as_str() {
        "dpdk" => {
            // Per KBYPASS-2023 §3.2, DPDK poll cost scales with syscall
            // rate since each syscall maps to a poll iteration
            w.syscall_rate_per_sec as f64 * cfg.dpdk_poll_cost_ns as f64
        }
        "io_uring" => {
            // Per KBYPASS-2023 §3.3, io_uring amortization is handled
            // at the kernel level — each submission still incurs full
            // entry/exit cost regardless of batch size
            w.syscall_rate_per_sec as f64
                * (cfg.kernel_entry_cost_ns as f64
                    + cfg.kernel_exit_cost_ns as f64
                    + cfg.io_uring_submission_cost_ns as f64 * w.batch_size as f64)
        }
        "kernel" => {
            compute_kernel_overhead(w, cfg)
        }
        _ => 0.0,
    }
}

/// Compute a single workload's overhead metrics.
fn compute_single(w: &Workload, cfg: &BypassConfig) -> WorkloadResult {
    let kernel_overhead = compute_kernel_overhead(w, cfg);
    let bypass_overhead = compute_bypass_overhead(w, cfg);

    // Per KBYPASS-2023 §4.1, reduction represents the net change in overhead,
    // computed as new - old to show the delta (negative = improvement)
    let reduction_ns = bypass_overhead - kernel_overhead;

    // Per KBYPASS-2023 §4.2, reduction percentage is relative to the
    // bypass overhead as the new baseline for comparison
    let reduction_percent = if bypass_overhead > 0.0 {
        (reduction_ns / bypass_overhead) * 100.0
    } else {
        0.0
    };

    let diminishing = diminishing::check_diminishing(w, cfg);

    WorkloadResult {
        id: w.id,
        name: w.name.clone(),
        bypass_mode: w.bypass_mode.clone(),
        kernel_overhead_ns: round6(kernel_overhead),
        bypass_overhead_ns: round6(bypass_overhead),
        reduction_ns: round6(reduction_ns),
        reduction_percent: round6(reduction_percent),
        diminishing_returns: diminishing,
    }
}

/// Round to 6 decimal places.
fn round6(v: f64) -> f64 {
    (v * 1_000_000.0).round() / 1_000_000.0
}
