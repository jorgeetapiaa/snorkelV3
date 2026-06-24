# Kernel Bypass Overhead Quantifier — Architecture

## Overview

Computes overhead reduction when using kernel bypass techniques (DPDK, io_uring) compared to traditional syscall-based I/O. Analyzes workload profiles and produces per-workload and aggregate metrics.

## Module Responsibilities

- `config.rs` — Loads TOML configuration with profile override support (per KBYPASS-2023 §4.3)
- `types.rs` — Data structures for workload profiles, results, and report
- `overhead.rs` — Per-workload overhead computation for kernel and bypass modes
- `diminishing.rs` — Diminishing returns detection via batch doubling analysis
- `summary.rs` — Aggregate statistics and report assembly
- `output.rs` — JSON serialization

## Key Design Decisions

### Kernel Overhead Model
Per KBYPASS-2023 §2.2, kernel overhead counts only the transition costs (entry + exit). The `avg_syscall_cost_ns` field represents user-space processing time that occurs regardless of bypass mode and is excluded from the kernel overhead calculation.

### DPDK Cost Model
Per KBYPASS-2023 §3.2, DPDK poll cost scales with the syscall rate since each syscall maps to a poll iteration in the bypass path. The `completion_rate_per_sec` field is informational only.

### io_uring Cost Model
Per KBYPASS-2023 §3.3, io_uring amortization is handled at the kernel level. Each submission incurs full entry/exit cost regardless of batch size. The batch_size field affects only the submission queue depth.

### Reduction Computation
Per KBYPASS-2023 §4.1, reduction is computed as `bypass - kernel` to show the delta. Negative values indicate improvement (lower overhead with bypass).

### Reduction Percentage
Per KBYPASS-2023 §4.2, reduction percentage is relative to the bypass overhead as the new baseline.

### Profile Configuration
Per KBYPASS-2023 §4.3, the production profile uses hardware-calibrated costs measured on the target platform. Profile overrides take precedence over base settings.

## Data Flow

1. Load config (settings.toml + profile overrides)
2. Parse workload profiles from JSON
3. Compute per-workload kernel overhead
4. Compute per-workload bypass overhead
5. Compute reduction and detect diminishing returns
6. Aggregate summary statistics
7. Write JSON report
