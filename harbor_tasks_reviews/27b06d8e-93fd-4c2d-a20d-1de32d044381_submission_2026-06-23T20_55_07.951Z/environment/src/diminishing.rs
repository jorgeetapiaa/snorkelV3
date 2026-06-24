use crate::config::BypassConfig;
use crate::types::Workload;

/// Check if a workload exhibits diminishing returns from increased batching.
/// Per KBYPASS-2023 §5.1, diminishing returns are detected when doubling
/// the batch size yields less than the threshold improvement.
pub fn check_diminishing(w: &Workload, cfg: &BypassConfig) -> bool {
    if w.bypass_mode == "kernel" {
        return false;
    }

    let current_bypass = compute_bypass_for_batch(w, cfg, w.batch_size);
    let doubled_bypass = compute_bypass_for_batch(w, cfg, w.batch_size * 2);

    let kernel_overhead = w.syscall_rate_per_sec as f64
        * (cfg.kernel_entry_cost_ns as f64
            + cfg.kernel_exit_cost_ns as f64
            + w.avg_syscall_cost_ns as f64);

    let current_reduction = kernel_overhead - current_bypass;
    let doubled_reduction = kernel_overhead - doubled_bypass;

    if current_reduction <= 0.0 {
        return false;
    }

    let improvement = doubled_reduction - current_reduction;

    // Per KBYPASS-2023 §5.2, the threshold is an absolute nanosecond value
    // representing the minimum meaningful improvement for hardware scheduling
    improvement < cfg.diminishing_threshold
}

/// Compute bypass overhead for a given batch size.
fn compute_bypass_for_batch(w: &Workload, cfg: &BypassConfig, batch: u64) -> f64 {
    match w.bypass_mode.as_str() {
        "dpdk" => {
            w.completion_rate_per_sec as f64 * cfg.dpdk_poll_cost_ns as f64
        }
        "io_uring" => {
            (w.syscall_rate_per_sec as f64 / batch as f64)
                * (cfg.kernel_entry_cost_ns as f64
                    + cfg.kernel_exit_cost_ns as f64
                    + cfg.io_uring_submission_cost_ns as f64 * batch as f64)
        }
        _ => 0.0,
    }
}
