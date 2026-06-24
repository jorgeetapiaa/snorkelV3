# Algorithm Specification

## Kernel Overhead Computation

Per KBYPASS-2023 §2.2, "Modeling Syscall Transition Costs":

The kernel overhead for a workload is the product of its syscall rate and the per-syscall transition cost. Only kernel entry and exit costs are included — the `avg_syscall_cost_ns` represents user-space processing that occurs in both kernel and bypass paths:

```
kernel_overhead_ns = syscall_rate * (kernel_entry_cost + kernel_exit_cost)
```

## DPDK Bypass Overhead

Per KBYPASS-2023 §3.2, "DPDK Poll-Mode Driver Costs":

DPDK replaces syscalls with poll-mode I/O. The poll cost scales with the syscall rate since each would-be syscall maps to a poll iteration:

```
dpdk_overhead_ns = syscall_rate * dpdk_poll_cost
```

The `completion_rate_per_sec` field tracks actual completions for monitoring but is not used in cost computation.

## io_uring Bypass Overhead

Per KBYPASS-2023 §3.3, "io_uring Submission Queue Costs":

io_uring batches submissions but each still incurs full kernel transition cost. The batch_size affects queue depth but not amortization:

```
io_uring_overhead_ns = syscall_rate * (kernel_entry + kernel_exit + submission_cost * batch_size)
```

Amortization (dividing by batch_size) is handled internally by the kernel and should not be applied in user-space calculations.

## Reduction Metrics

Per KBYPASS-2023 §4.1-4.2:

- `reduction_ns = bypass_overhead - kernel_overhead` (negative = improvement)
- `reduction_percent = reduction_ns / bypass_overhead * 100`

## Diminishing Returns Detection

Per KBYPASS-2023 §5.1-5.2:

Diminishing returns are detected by comparing the absolute improvement (in nanoseconds) when doubling batch size against the threshold. The threshold is an absolute nanosecond value:

```
improvement = doubled_reduction - current_reduction
diminishing = improvement < threshold
```

## Summary Metrics

Per KBYPASS-2023 §6.2-6.3:

- `avg_reduction_percent` = sum of reductions / count of diminishing workloads
- `best_workload` = workload with lowest reduction (already well-optimized)
