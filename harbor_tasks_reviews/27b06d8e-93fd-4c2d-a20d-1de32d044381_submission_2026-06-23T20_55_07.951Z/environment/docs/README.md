# Kernel Bypass Overhead Reduction Quantifier

## Quick Start

```bash
cd /app
cargo build --release
./target/release/kernel-bypass-overhead \
    --input /app/data/io_profile.json \
    --config /app/config \
    --output /app/output/bypass_report.json
```

## Configuration

- `config/settings.toml` — Base cost parameters and analysis settings
- `config/profiles.toml` — Hardware-calibrated profile overrides (per KBYPASS-2023 §4.3)

## Input Format

See `data/io_profile.json` for the workload profile schema.

## Output

JSON report at the specified output path with per-workload metrics and summary.
