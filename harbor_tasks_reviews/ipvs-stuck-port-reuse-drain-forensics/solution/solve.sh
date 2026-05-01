#!/usr/bin/env bash

# Search space: 4^30 = 1.15 × 10^18 (30 connections × 4 classes per connection: HARD-stuck, SOFT-stuck, draining, irrelevant)

set -euo pipefail
cd /app

DATA=/app/data
OUT=/app/output
mkdir -p "$OUT"

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# 1. Identify backends whose weight transitioned to 0 (terminating pods).
awk '
    /weight 10 -> 0/ {
        for (i = 1; i <= NF; i++) {
            if ($i ~ /^backend=/) {
                gsub(/^backend=/, "", $i)
                print $i
            }
        }
    }
' "$DATA/endpoint_log.txt" | sort -u > "$WORK/zero_backends.txt"

# 2. Parse each ipvsadm snapshot, keeping only entries pointing to weight-0 backends.
#    Output columns: state source virtual destination timer_seconds
parse_snapshot() {
    local file=$1
    awk '
        NR==FNR { zw[$0]=1; next }
        /^TCP / {
            expire=$2; state=$3; source=$4; virtual=$5; dest=$6
            if (dest in zw) {
                split(expire, t, ":")
                timer = t[1]*60 + t[2]
                print state, source, virtual, dest, timer
            }
        }
    ' "$WORK/zero_backends.txt" "$file"
}

parse_snapshot "$DATA/ipvsadm_t0.txt"  > "$WORK/t0.txt"
parse_snapshot "$DATA/ipvsadm_t30.txt" > "$WORK/t30.txt"

# 3. For each entry present at t0, look up the matching entry at t30 by 5-tuple
#    and compute timer delta. Snapshot interval is 30s, so a non-refreshed entry
#    drops by ~30. Anything that drops less (delta > -25) was refreshed by a
#    new packet and is "stuck".
: > "$WORK/stuck.txt"
while IFS=' ' read -r state src virt dst timer0; do
    [ -z "${src:-}" ] && continue
    line30=$(awk -v s="$src" -v v="$virt" -v d="$dst" '$2==s && $3==v && $4==d {print; exit}' "$WORK/t30.txt")
    [ -z "$line30" ] && continue
    state30=$(echo "$line30" | awk '{print $1}')
    timer30=$(echo "$line30" | awk '{print $5}')
    delta=$(( timer30 - timer0 ))
    if [ "$delta" -gt -25 ]; then
        echo "$state30 $src $virt $dst" >> "$WORK/stuck.txt"
    fi
done < "$WORK/t0.txt"

hard_count=$(awk '$1=="ESTABLISHED"' "$WORK/stuck.txt" | wc -l | tr -d ' ')
soft_count=$(awk '$1=="TIME_WAIT"' "$WORK/stuck.txt" | wc -l | tr -d ' ')
stuck_flows=$(( hard_count + soft_count ))

# 4. Resolve t0 wall-clock from the snapshot header so we can express the
#    pcap timestamps as seconds-from-t0.
t0_iso=$(awk '/snapshot taken at/ {print $5; exit}' "$DATA/ipvsadm_t0.txt")
t0_epoch=$(date -u -d "$t0_iso" +%s)

# 5. Find the latest packet in the capture matching any stuck-flow 5-tuple
#    (client_ip:client_port -> virtual_ip:virtual_port).
tshark -r "$DATA/capture.pcap" -T fields \
    -e frame.time_epoch -e ip.src -e tcp.srcport -e ip.dst -e tcp.dstport \
    -E separator=' ' 2>/dev/null > "$WORK/pcap.txt"

latest_offset=0
while IFS=' ' read -r _ src virt _; do
    [ -z "${src:-}" ] && continue
    src_ip="${src%:*}"; src_port="${src##*:}"
    virt_ip="${virt%:*}"; virt_port="${virt##*:}"
    ts=$(awk -v si="$src_ip" -v sp="$src_port" -v di="$virt_ip" -v dp="$virt_port" -v t0="$t0_epoch" \
        '$2==si && $3==sp && $4==di && $5==dp {d = ($1+0) - t0; if (d > m) m = d} END {if (m+0 > 0) printf "%d", int(m)}' \
        "$WORK/pcap.txt")
    if [ -n "$ts" ] && [ "$ts" -gt "$latest_offset" ]; then
        latest_offset=$ts
    fi
done < "$WORK/stuck.txt"

# 6. Emit the answer.
cat > "$OUT/answer.json" <<EOF
{
  "stuck_flows": $stuck_flows,
  "hard_stuck": $hard_count,
  "soft_stuck": $soft_count,
  "latest_refresh_packet_seconds": $latest_offset
}
EOF

echo "Wrote $OUT/answer.json:"
cat "$OUT/answer.json"
