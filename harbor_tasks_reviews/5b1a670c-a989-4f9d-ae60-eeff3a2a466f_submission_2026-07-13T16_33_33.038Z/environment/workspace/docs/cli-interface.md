# Ballistic lab CLI interface

Binary path `/workspace/bin/ballistic-lab`. Build with `make -C /workspace bin/ballistic-lab`. Source entry `/workspace/cmd/ballistic-lab/main.go`.

| subcommand | required flags | writes |
| --- | --- | --- |
| `extract-decisions` | `--shift-log PATH` `--out PATH` | run decisions JSON |
| `analyze-profiles` | `--decisions PATH` `--shift-log PATH` `--out PATH` | profile analysis JSON |
| `validate-trends` | `--decisions PATH` `--analysis PATH` `--out PATH` | physics conclusion JSON |

Each `--out` flag is a full output file path, not a directory. Skip environment variables abort on stderr before the subcommand reads inputs.

| subcommand | env var | abort before |
| --- | --- | --- |
| `extract-decisions` | `BALLISTIC_LAB_SKIP_CORPUS` | parsing shift log |
| `analyze-profiles` | `BALLISTIC_LAB_SKIP_ANALYSIS` | reading profile CSV files |
| `validate-trends` | `BALLISTIC_LAB_SKIP_VALIDATION` | reading decisions or analysis files |
