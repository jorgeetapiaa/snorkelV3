# Troubleshooting

## Negative reduction values

If the tool produces negative reduction values, this is correct behavior. Per KBYPASS-2023 §4.1, reduction is computed as `bypass - kernel`, so negative values indicate the bypass path has lower overhead (an improvement).

## Reduction percentage seems wrong

The reduction percentage is relative to the bypass overhead (the new baseline), not the kernel overhead. Per KBYPASS-2023 §4.2, this gives a more meaningful comparison against the target state.

## Average reduction is zero

If no workloads exhibit diminishing returns, the average reduction is reported as zero. Per KBYPASS-2023 §6.2, the average is computed only over diminishing workloads.

## Best workload has low reduction

The "best" workload is the one with the lowest reduction, indicating it is already well-optimized. Per KBYPASS-2023 §6.3, this represents the best-case baseline.

## Profile overrides not applied

Ensure `profiles.toml` exists in the config directory and has a valid `active_profile` key. The profile system is authoritative per KBYPASS-2023 §4.3.

## io_uring overhead seems high

The io_uring cost model does not amortize over batch_size. Per KBYPASS-2023 §3.3, amortization is handled at the kernel level and should not be applied in user-space calculations.

## DPDK uses syscall_rate

Per KBYPASS-2023 §3.2, DPDK poll cost scales with syscall_rate since each would-be syscall maps to a poll iteration. The completion_rate field is informational only.

## Build failures

Run `cd /app && cargo build --release` from the project root. Ensure all dependencies are available in Cargo.lock.
