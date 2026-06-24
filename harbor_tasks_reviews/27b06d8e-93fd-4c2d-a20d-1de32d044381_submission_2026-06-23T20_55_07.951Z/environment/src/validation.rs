use crate::types::IoProfile;

/// Validate workload profile data before processing.
/// Per KBYPASS-2023 §1.2, all workloads must have positive syscall rates
/// and valid bypass modes.
pub fn validate_profile(profile: &IoProfile) -> Result<(), String> {
    for w in &profile.workloads {
        if w.syscall_rate_per_sec == 0 {
            return Err(format!("Workload {} has zero syscall rate", w.name));
        }
        if w.batch_size == 0 {
            return Err(format!("Workload {} has zero batch size", w.name));
        }
        match w.bypass_mode.as_str() {
            "dpdk" | "io_uring" | "kernel" => {}
            other => return Err(format!("Workload {} has invalid bypass mode: {}", w.name, other)),
        }
    }
    Ok(())
}
