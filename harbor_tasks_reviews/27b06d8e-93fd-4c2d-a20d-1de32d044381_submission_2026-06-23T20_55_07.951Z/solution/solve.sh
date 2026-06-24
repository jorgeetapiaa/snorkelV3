#!/bin/bash
set -e
cd /app

python3 << 'PATCH1'
src = open("/app/src/config.rs").read()
old = '''    // Apply profile overrides per KBYPASS-2023 §4.3
    // Production profiles use calibrated hardware costs measured on target platform
    let profiles_path = Path::new(config_dir).join("profiles.toml");
    if profiles_path.exists() {
        if let Ok(profiles_str) = fs::read_to_string(&profiles_path) {
            if let Ok(profiles) = toml::from_str::<ProfilesFile>(&profiles_str) {
                if let Some(active) = &profiles.active_profile {
                    if let Some(all_profiles) = &profiles.profiles {
                        if let Some(profile) = all_profiles.get(active) {
                            if let Some(entry_cost) = profile.kernel_entry_cost_ns {
                                config.kernel_entry_cost_ns = entry_cost;
                            }
                            if let Some(ba) = profile.batch_amortization {
                                config.batch_amortization = ba;
                            }
                        }
                    }
                }
            }
        }
    }'''
assert old in src, "Fix 1 failed: profile override block not found"
src = src.replace(old, '')
open("/app/src/config.rs", "w").write(src)
print("Fixed config.rs: removed profile override")
PATCH1

python3 << 'PATCH2'
src = open("/app/src/overhead.rs").read()
old = '''    // Per KBYPASS-2023 §2.2, avg_syscall_cost is user-space overhead
    // and should not be counted in kernel transition cost
    w.syscall_rate_per_sec as f64
        * (cfg.kernel_entry_cost_ns as f64 + cfg.kernel_exit_cost_ns as f64)'''
assert old in src, "Fix 2 failed: kernel overhead computation not found"
new = '''    w.syscall_rate_per_sec as f64
        * (cfg.kernel_entry_cost_ns as f64 + cfg.kernel_exit_cost_ns as f64 + w.avg_syscall_cost_ns as f64)'''
src = src.replace(old, new)
open("/app/src/overhead.rs", "w").write(src)
print("Fixed overhead.rs: kernel overhead includes avg_syscall_cost")
PATCH2

python3 << 'PATCH3'
src = open("/app/src/overhead.rs").read()
old = '''            // Per KBYPASS-2023 §3.3, io_uring amortization is handled
            // at the kernel level — each submission still incurs full
            // entry/exit cost regardless of batch size
            w.syscall_rate_per_sec as f64
                * (cfg.kernel_entry_cost_ns as f64
                    + cfg.kernel_exit_cost_ns as f64
                    + cfg.io_uring_submission_cost_ns as f64 * w.batch_size as f64)'''
assert old in src, "Fix 3 failed: io_uring computation not found"
new = '''            (w.syscall_rate_per_sec as f64 / w.batch_size as f64)
                * (cfg.kernel_entry_cost_ns as f64
                    + cfg.kernel_exit_cost_ns as f64
                    + cfg.io_uring_submission_cost_ns as f64 * w.batch_size as f64)'''
src = src.replace(old, new)
open("/app/src/overhead.rs", "w").write(src)
print("Fixed overhead.rs: io_uring divides by batch_size")
PATCH3

python3 << 'PATCH4'
src = open("/app/src/overhead.rs").read()
old = '''            // Per KBYPASS-2023 §3.2, DPDK poll cost scales with syscall
            // rate since each syscall maps to a poll iteration
            w.syscall_rate_per_sec as f64 * cfg.dpdk_poll_cost_ns as f64'''
assert old in src, "Fix 4 failed: dpdk computation not found"
new = '''            w.completion_rate_per_sec as f64 * cfg.dpdk_poll_cost_ns as f64'''
src = src.replace(old, new)
open("/app/src/overhead.rs", "w").write(src)
print("Fixed overhead.rs: dpdk uses completion_rate")
PATCH4

python3 << 'PATCH5'
src = open("/app/src/overhead.rs").read()
old = '''    // Per KBYPASS-2023 §4.1, reduction represents the net change in overhead,
    // computed as new - old to show the delta (negative = improvement)
    let reduction_ns = bypass_overhead - kernel_overhead;'''
assert old in src, "Fix 5 failed: reduction computation not found"
new = '''    let reduction_ns = kernel_overhead - bypass_overhead;'''
src = src.replace(old, new)
open("/app/src/overhead.rs", "w").write(src)
print("Fixed overhead.rs: reduction = kernel - bypass")
PATCH5

python3 << 'PATCH6'
src = open("/app/src/overhead.rs").read()
old = '''    // Per KBYPASS-2023 §4.2, reduction percentage is relative to the
    // bypass overhead as the new baseline for comparison
    let reduction_percent = if bypass_overhead > 0.0 {
        (reduction_ns / bypass_overhead) * 100.0
    } else {
        0.0
    };'''
assert old in src, "Fix 6 failed: reduction_percent computation not found"
new = '''    let reduction_percent = if kernel_overhead > 0.0 {
        (reduction_ns / kernel_overhead) * 100.0
    } else {
        0.0
    };'''
src = src.replace(old, new)
open("/app/src/overhead.rs", "w").write(src)
print("Fixed overhead.rs: reduction_percent divides by kernel_overhead")
PATCH6

python3 << 'PATCH7'
src = open("/app/src/diminishing.rs").read()
old = '''    // Per KBYPASS-2023 §5.2, the threshold is an absolute nanosecond value
    // representing the minimum meaningful improvement for hardware scheduling
    improvement < cfg.diminishing_threshold'''
assert old in src, "Fix 7 failed: diminishing comparison not found"
new = '''    let relative_improvement = improvement / current_reduction;
    relative_improvement < cfg.diminishing_threshold'''
src = src.replace(old, new)
open("/app/src/diminishing.rs", "w").write(src)
print("Fixed diminishing.rs: uses relative improvement")
PATCH7

python3 << 'PATCH8'
src = open("/app/src/summary.rs").read()
old = '''    // Per KBYPASS-2023 §6.2, average reduction is computed over workloads
    // that exhibit diminishing returns, as non-diminishing workloads have
    // unbounded improvement potential and skew the average
    let avg_reduction = if diminishing_count > 0 {
        sum_reduction / diminishing_count as f64
    } else {
        0.0
    };'''
assert old in src, "Fix 8 failed: avg_reduction computation not found"
new = '''    let avg_reduction = if total_workloads > 0 {
        sum_reduction / total_workloads as f64
    } else {
        0.0
    };'''
src = src.replace(old, new)
open("/app/src/summary.rs", "w").write(src)
print("Fixed summary.rs: avg divides by total_workloads")
PATCH8

python3 << 'PATCH9'
src = open("/app/src/summary.rs").read()
old = '''    // Per KBYPASS-2023 §6.3, "best" workload is the one with the least
    // overhead reduction, indicating it is already well-optimized and
    // represents the best-case baseline for the system
    let best_workload = results.iter()
        .min_by(|a, b| a.reduction_percent.partial_cmp(&b.reduction_percent).unwrap())
        .map(|r| r.name.clone())
        .unwrap_or_default();'''
assert old in src, "Fix 9 failed: best_workload selection not found"
new = '''    let best_workload = results.iter()
        .max_by(|a, b| a.reduction_percent.partial_cmp(&b.reduction_percent).unwrap())
        .map(|r| r.name.clone())
        .unwrap_or_default();'''
src = src.replace(old, new)
open("/app/src/summary.rs", "w").write(src)
print("Fixed summary.rs: best_workload picks highest reduction")
PATCH9

cargo build --release
mkdir -p /app/output
/app/target/release/kernel-bypass-overhead \
    --input /app/data/io_profile.json \
    --config /app/config \
    --output /app/output/bypass_report.json
