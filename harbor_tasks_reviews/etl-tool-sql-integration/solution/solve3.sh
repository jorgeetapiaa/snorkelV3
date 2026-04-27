#!/bin/bash
set -e

cat >/app/etl_tool.sh <<'EOF'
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
  sqlite3 -csv "$source_db" "$query" >"$output_csv"
}

transform_phase() {
  local input_csv="$1"
  local output_csv="$2"
  local min_amount="$3"
  awk -F',' -v min="$min_amount" '
    BEGIN { OFS="," }
    {
      customer=$1
      amount=$2+0
      if (amount >= min) {
        total[customer]+=amount
        count[customer]+=1
      }
    }
    END {
      for (customer in total) {
        printf "%s,%.2f,%d\n", customer, total[customer], count[customer]
      }
    }
  ' "$input_csv" | sort >"$output_csv"
}

load_phase() {
  local target_db="$1"
  local transformed_csv="$2"
  sqlite3 "$target_db" <<SQL
CREATE TABLE IF NOT EXISTS customer_totals (
  customer_name TEXT PRIMARY KEY,
  total_amount REAL NOT NULL,
  transaction_count INTEGER NOT NULL
);
DELETE FROM customer_totals;
SQL
  while IFS=',' read -r customer total count; do
    sqlite3 "$target_db" <<SQL
INSERT INTO customer_totals (customer_name, total_amount, transaction_count)
VALUES ('$customer', $total, $count);
SQL
  done <"$transformed_csv"
}

run_phase() {
  local source_db="$1"
  local target_db="$2"
  local min_amount="$3"
  local tmp_extract tmp_transform
  tmp_extract="$(mktemp)"
  tmp_transform="$(mktemp)"
  trap "rm -f -- \"$tmp_extract\" \"$tmp_transform\"" EXIT
  extract_phase "$source_db" "SELECT customer_name, amount FROM sales;" "$tmp_extract"
  transform_phase "$tmp_extract" "$tmp_transform" "$min_amount"
  load_phase "$target_db" "$tmp_transform"
  local extracted_count loaded_count
  extracted_count="$(awk 'END{print NR}' "$tmp_extract")"
  loaded_count="$(awk 'END{print NR}' "$tmp_transform")"
  echo "ETL completed: extracted=${extracted_count}, loaded=${loaded_count}"
}

if [[ $# -lt 1 ]]; then print_usage; exit 1; fi
mode="$1"; shift
case "$mode" in
  extract)
    source=""; query=""; output=""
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
    input=""; output=""; min_amount=""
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
    source=""; target=""; min_amount=""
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
EOF

chmod +x /app/etl_tool.sh
