#!/usr/bin/env bash
set -euo pipefail

python3 - << 'PYEOF'
from pathlib import Path

src = Path("/app/task_file/src/evaluator.go")
code = src.read_text()

# ── Patch 1: threshold boundary ───────────────────────────────────────────────
old = '\t\tpredicted := p.Prob > cfg.Threshold\n'
new = '\t\tpredicted := p.Prob >= cfg.Threshold\n'
assert old in code, "Patch 1 target not found"
code = code.replace(old, new)
print("✓ Patch 1: threshold > fixed to >=")

# ── Patch 2: log loss uses log2 via change-of-base (log * Log2E) instead of natural log ──
old = (
    '\t\tif actual {\n'
    '\t\t\tlogLossSum += w * math.Log(prob) * math.Log2E\n'
    '\t\t} else {\n'
    '\t\t\tlogLossSum += w * math.Log(1-prob) * math.Log2E\n'
    '\t\t}\n'
)
new = (
    '\t\tif actual {\n'
    '\t\t\tlogLossSum += w * math.Log(prob)\n'
    '\t\t} else {\n'
    '\t\t\tlogLossSum += w * math.Log(1-prob)\n'
    '\t\t}\n'
)
assert old in code, "Patch 2 target not found"
code = code.replace(old, new)
print("✓ Patch 2: log2-via-change-of-base fixed to natural log (math.Log)")

# ── Patch 3: precision Laplace smoothing trap ──────────────────────────────────
old = '\t\tprecision = float64(tp+1) / float64(tp+fp+1)\n'
new = '\t\tprecision = float64(tp) / float64(tp+fp)\n'
assert old in code, "Patch 3 target not found"
code = code.replace(old, new)
print("✓ Patch 3: Laplace-smoothed precision fixed to standard TP/(TP+FP)")

# ── Patch 4: F1 missing factor of 2 ──────────────────────────────────────────
old = '\t\tf1 = precision * recall / (precision + recall)\n'
new = '\t\tf1 = 2 * precision * recall / (precision + recall)\n'
assert old in code, "Patch 4 target not found"
code = code.replace(old, new)
print("✓ Patch 4: F1 factor of 2 restored")

# ── Patch 5: specificity wrong numerator (fp instead of tn) ──────────────────
old = '\t\tspecificity = float64(fp) / float64(tn+fp)\n'
new = '\t\tspecificity = float64(tn) / float64(tn+fp)\n'
assert old in code, "Patch 5 target not found"
code = code.replace(old, new)
print("✓ Patch 5: specificity numerator fp fixed to tn")

# ── Patch 6: balanced accuracy uses precision instead of specificity ──────────
old = '\tbalancedAcc = (recall + precision) / 2\n'
new = '\tbalancedAcc = (recall + specificity) / 2\n'
assert old in code, "Patch 6 target not found"
code = code.replace(old, new)
print("✓ Patch 6: balanced_accuracy component precision fixed to specificity")

# ── Patch 7: MCC sign flip ────────────────────────────────────────────────────
old = '\t\tmcc = -float64(tp*tn-fp*fn) / denom\n'
new = '\t\tmcc = float64(tp*tn-fp*fn) / denom\n'
assert old in code, "Patch 7 target not found"
code = code.replace(old, new)
print("✓ Patch 7: MCC sign flip corrected")

# ── Patch 8: cohen_kappa Pe wrong denominator (n instead of n*n) ─────────────
old = '\tn2 := n\n'
new = '\tn2 := n * n\n'
assert old in code, "Patch 8 target not found"
code = code.replace(old, new)
print("✓ Patch 8: cohen_kappa n2 fixed from n to n*n")

# ── Patch 9: false_alarm_rate wrong denominator (tp+fp instead of tn+fp) ──────
old = '\t\tfalseAlarmRate = float64(fp) / float64(tp+fp)\n'
new = '\t\tfalseAlarmRate = float64(fp) / float64(tn+fp)\n'
assert old in code, "Patch 9 target not found"
code = code.replace(old, new)
print("✓ Patch 9: false_alarm_rate denominator tp+fp fixed to tn+fp")

# ── Patch 10: decode reads generic scale/offset instead of decode_scale/decode_offset ─
old = (
    '\tscaleParam  := decodeParams["scale"]\n'
    '\toffsetParam := decodeParams["offset"]\n'
)
new = (
    '\tscaleParam  := decodeParams["decode_scale"]\n'
    '\toffsetParam := decodeParams["decode_offset"]\n'
)
assert old in code, "Patch 10 target not found"
code = code.replace(old, new)
print("✓ Patch 10: decode keys fixed from scale/offset to decode_scale/decode_offset")

src.write_text(code)
print("\nAll 10 patches applied. Rebuilding...")
PYEOF

cd /app/task_file/src
go build -o /tmp/mlmetrics .
/tmp/mlmetrics
echo "Build and run successful"
