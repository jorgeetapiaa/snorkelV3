#!/bin/bash
set -euo pipefail

print_usage() {
  cat <<'USAGE'
Usage:
  /app/etl_tool.sh extract --source <db> --query <sql> --output <csv>
  /app/etl_tool.sh transform --input <csv> --output <csv> --min-amount <number>
  /app/etl_tool.sh run --source <db> --target <db> --min-amount <number>
USAGE
}

extract_phase() {
  local source_db="$1"
  local query="$2"
  local output_csv="$3"
  # TODO: connect to sqlite source DB, run query, write CSV rows.
  echo "extract not implemented" >&2
  return 1
}

transform_phase() {
  local input_csv="$1"
  local output_csv="$2"
  local min_amount="$3"
  # TODO: filter by threshold, aggregate totals/counts, and write output CSV.
  echo "transform not implemented" >&2
  return 1
}

load_phase() {
  local target_db="$1"
  local transformed_csv="$2"
  # TODO: create/load destination table from transformed CSV.
  echo "load not implemented" >&2
  return 1
}

run_phase() {
  local source_db="$1"
  local target_db="$2"
  local min_amount="$3"
  local tmp_extract tmp_transform
  tmp_extract="$(mktemp)"
  tmp_transform="$(mktemp)"
  trap "rm -f -- \"$tmp_extract\" \"$tmp_transform\"" EXIT
  # TODO: chain extract -> transform -> load, then print success summary.
  echo "run not implemented" >&2
  return 1
}

if [[ $# -lt 1 ]]; then print_usage; exit 1; fi
mode="$1"
shift
case "$mode" in
  extract)
    source=""
    query=""
    output=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --source) source="$2"; shift 2 ;;
        --query) query="$2"; shift 2 ;;
        --output) output="$2"; shift 2 ;;
        *) echo "Unknown arg: $1" >&2; exit 1 ;;
      esac
    done
    [[ -n "$source" && -n "$query" && -n "$output" ]] || { print_usage; exit 1; }
    extract_phase "$source" "$query" "$output"
    ;;
  transform)
    input=""
    output=""
    min_amount=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --input) input="$2"; shift 2 ;;
        --output) output="$2"; shift 2 ;;
        --min-amount) min_amount="$2"; shift 2 ;;
        *) echo "Unknown arg: $1" >&2; exit 1 ;;
      esac
    done
    [[ -n "$input" && -n "$output" && -n "$min_amount" ]] || { print_usage; exit 1; }
    transform_phase "$input" "$output" "$min_amount"
    ;;
  run)
    source=""
    target=""
    min_amount=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --source) source="$2"; shift 2 ;;
        --target) target="$2"; shift 2 ;;
        --min-amount) min_amount="$2"; shift 2 ;;
        *) echo "Unknown arg: $1" >&2; exit 1 ;;
      esac
    done
    [[ -n "$source" && -n "$target" && -n "$min_amount" ]] || { print_usage; exit 1; }
    run_phase "$source" "$target" "$min_amount"
    ;;
  *) print_usage; exit 1 ;;
esac
