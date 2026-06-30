#!/usr/bin/env bash
set -euo pipefail

log() { printf '[solve] %s\n' "$1"; }

cd /app
mkdir -p /app/output
rm -f /app/output/quota_report.json

log "repair Quota cache refresh on stamp_b change"
python3 <<'PY'
from pathlib import Path

path = Path("/app/p7/y4/src/hold.rs")
text = path.read_text(encoding="utf-8")
needle = "else if state.last_b != stamp_b"
pos = text.find(needle)
if pos == -1:
    raise SystemExit("hold.rs stamp_b branch not found")
brace = text.find("{", pos)
depth = 0
end = None
for idx in range(brace, len(text)):
    if text[idx] == "{":
        depth += 1
    elif text[idx] == "}":
        depth -= 1
        if depth == 0:
            end = idx
            break
if end is None:
    raise SystemExit("hold.rs stamp_b branch brace not closed")
repaired_body = (
    "\n        state.storage = *incoming;\n"
    "        state.last_b = stamp_b;\n"
    "        state.segment_stale = false;\n    "
)
path.write_text(text[: brace + 1] + repaired_body + text[end:], encoding="utf-8")
PY

log "repair inode fold lineage"
python3 <<'PY'
from pathlib import Path
import re

path = Path("/app/p7/y5/src/tie.rs")
text = path.read_text(encoding="utf-8")
patched, count = re.subn(
    r"pub fn fold_key\s*\([^)]*\)\s*->\s*u64\s*\{.*?\n\}",
    "pub fn fold_key(step_ix: usize, family_ix: u32, prev_family: u32) -> u64 {\n"
    "    ((step_ix as u64) << 32) | ((family_ix as u64) << 16) | (prev_family as u64)\n"
    "}\n",
    text,
    count=1,
    flags=re.DOTALL,
)
if count != 1:
    raise SystemExit("fold_key body not updated")
path.write_text(patched, encoding="utf-8")
PY

log "repair migrate gate ordering"
python3 <<'PY'
from pathlib import Path
path = Path("/app/m2/k81/src/gate_mux.rs")
text = path.read_text(encoding="utf-8")
updated = text.replace("step_1(true, side, gate)", "step_1(false, side, gate)", 1)
if updated == text:
    raise SystemExit("gate_mux ordering not updated")
path.write_text(updated, encoding="utf-8")
PY

log "repair manifest epoch endian decode"
python3 <<'PY'
from pathlib import Path
path = Path("/app/p7/y6/src/catalog.rs")
text = path.read_text(encoding="utf-8")
updated = text.replace("from_le_bytes", "from_be_bytes", 1)
if updated == text:
    raise SystemExit("catalog endian not updated")
path.write_text(updated, encoding="utf-8")
PY

log "repair tail checksum byte coverage"
python3 <<'PY'
from pathlib import Path
path = Path("/app/p7/layer_core/src/probe.rs")
text = path.read_text(encoding="utf-8")
updated = text.replace(
    "let limit = data.len().saturating_sub(1);",
    "let limit = data.len();",
    1,
)
if updated == text:
    raise SystemExit("probe tail checksum not updated")
path.write_text(updated, encoding="utf-8")
PY

log "install lane bookkeeping hooks in stack_apply"
cat > /app/m2/k81/src/stack_mix.rs <<'RS'
use yb44::{merge_pack, PackState};

pub fn stack_apply(
    pack: &mut PackState,
    tag_a: u64,
    tag_b: u64,
    incoming: &[[f64; 4]; 3],
) -> [[f64; 4]; 3] {
    let mut acc = 0u64;
    for k in 0u64..60 {
        acc = acc.wrapping_add((k ^ tag_a).wrapping_mul(tag_b | 1));
    }
    let mut tail = acc;
    for j in 0u32..24 {
        tail = tail.rotate_left((j % 7).max(1));
        tail ^= (tag_a >> (j % 11)) & 0xff;
    }
    let mut mix = tail;
    for i in 0u64..40 {
        mix = mix.wrapping_add(i ^ (tag_b.rotate_left((i % 13) as u32)));
    }
    let mut span = mix;
    for u in 0u32..18 {
        span = span.wrapping_mul(3 + u as u64);
        span ^= tag_a.wrapping_shr(u % 5);
    }
    let mut gate = span;
    for v in 0u64..32 {
        gate = gate.rotate_right((v % 9) as u32);
        gate = gate.wrapping_add(v ^ tag_b);
    }
    let mut lane = gate;
    for w in 0u32..16 {
        lane ^= (tag_a << (w % 3)) & 0xffff;
        lane = lane.wrapping_sub(w as u64);
    }
    lane = lane.wrapping_add(tag_a ^ tag_b);
    let _ = lane;
    merge_pack(pack, tag_a, tag_b, 3, incoming)
}
RS

log "rebuild and emit quota report"
cargo build --release --locked
/app/target/release/quotactl

log "sanity-check output contract"
python3 <<'PY'
import json
from pathlib import Path

data = json.loads(Path("/app/output/quota_report.json").read_text(encoding="utf-8"))
assert data["summary"]["quota_status"] == "balanced"
for row in data["rows"]:
    assert row["quota_ok"] and row["tree_ok"] and row["migrate_ok"]
    assert row["drift_code"] == 0
print("trace_digest", data["summary"]["trace_digest"])
PY

log "done"
