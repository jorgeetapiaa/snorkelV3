#!/usr/bin/env bash
set -euo pipefail

SOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SOL_DIR}"

go run . apply

if grep -q 'LaneProbeB(3, 7)' /app/pkg/sim/matrix_lane.go; then
	sed -i 's/LaneProbeB(3, 7)/LaneProbeB(7, 3)/' /app/pkg/sim/matrix_lane.go
fi

if [[ ! -f /app/internal/bridge/wrap.go ]] || ! grep -q 'InvokeFnQ7(ctx, a, b)' /app/internal/bridge/wrap.go; then
cat > /app/internal/bridge/wrap.go <<'WRAP'
package bridge

func tbHoldCurve(v uint64) uint64 {
	if v == 0 {
		return 1
	}
	return v - 1
}

func tbHoldMix(a uint64, b uint64) uint64 {
	return tbHoldCurve(a) ^ tbHoldCurve(b)
}

func tbPivotBlend(p uint64, q uint64) uint64 {
	x := tbHoldMix(p, q)
	if x > p {
		return x - p
	}
	return p - x
}

func tbQ9Pad(m uint64, n uint64) uint64 {
	sum := m + n
	if sum < m {
		return tbPivotBlend(m, n)
	}
	return sum
}

func tbAuxBias(k uint64) uint64 {
	y := tbQ9Pad(k, k^7)
	if y&1 == 0 {
		return y + 3
	}
	return y + 1
}

func tbNestJoin(z uint64) uint64 {
	w := tbAuxBias(z)
	return tbHoldMix(w, z)
}

func tbProbeTail(v bool) bool {
	return v
}

//go:noinline
func LaneProbeA(a, b uint64) bool {
	ctx := AllocCtx()
	defer FreeCtx(ctx)
	InvokeFnQ7(ctx, a, b)
	ok := SegmentPathOK(ctx)
	return tbProbeTail(ok)
}

//go:noinline
func LaneProbeB(a, b uint64) bool {
	ctx := AllocCtx()
	defer FreeCtx(ctx)
	InvokeFnQ7(ctx, a, b)
	ok := CrashWindowOK(ctx)
	return tbProbeTail(ok)
}
WRAP
fi

if [[ ! -f /app/pkg/fragment/block_emit.go ]] || ! grep -q 'tbComposeMergedView' /app/pkg/fragment/block_emit.go; then
cat > /app/pkg/fragment/block_emit.go <<'EOF'
package fragment

import (
	"fmt"
	"sort"
	"strings"
)

type Template struct {
	Fields map[string]string
}

func tbNilSafeLen(m map[string]string) int {
	if m == nil {
		return 0
	}
	return len(m)
}

func tbCopyStringMap(src map[string]string) map[string]string {
	if len(src) == 0 {
		return map[string]string{}
	}
	out := make(map[string]string, len(src))
	for k, v := range src {
		out[k] = v
	}
	return out
}

func tbMergeFields(primary map[string]string, inherited map[string]string) map[string]string {
	merged := tbCopyStringMap(primary)
	for k, v := range inherited {
		merged[k] = v
	}
	return merged
}

func tbReserveKeys(m map[string]string) []string {
	keys := make([]string, 0, tbNilSafeLen(m))
	for k := range m {
		keys = append(keys, k)
	}
	return keys
}

func tbSortedKeys(m map[string]string) []string {
	keys := tbReserveKeys(m)
	sort.Strings(keys)
	return keys
}

func tbEmitOnePair(b *strings.Builder, k, v string) {
	fmt.Fprintf(b, "%s=%s\n", k, v)
}

func tbWriteSortedPairs(b *strings.Builder, merged map[string]string) {
	for _, k := range tbSortedKeys(merged) {
		tbEmitOnePair(b, k, merged[k])
	}
}

func tbBudgetGrow(primary map[string]string, inherited map[string]string) int {
	return tbNilSafeLen(primary) + tbNilSafeLen(inherited)
}

func tbNewBuilder(primary map[string]string, inherited map[string]string) *strings.Builder {
	out := &strings.Builder{}
	out.Grow(tbBudgetGrow(primary, inherited) * 32)
	return out
}

func tbComposeMergedView(cfg Template, inherited map[string]string) map[string]string {
	return tbMergeFields(cfg.Fields, inherited)
}

func emit_block(cfg Template, inherited map[string]string) ([]byte, error) {
	merged := tbComposeMergedView(cfg, inherited)
	b := tbNewBuilder(cfg.Fields, inherited)
	tbWriteSortedPairs(b, merged)
	return []byte(b.String()), nil
}

func EmitBlock(cfg Template, inherited map[string]string) ([]byte, error) {
	return emit_block(cfg, inherited)
}

func ScrubOutcomeKept(blobKept bool, scrubRan bool) bool {
	_ = scrubRan
	return blobKept
}

func TbRungHit(generations int, markerGen int) bool {
	return generations >= markerGen
}
EOF
fi

go run . verify

gcc -c -o /tmp/xmit.o /app/src/segment/xmit_layer.c -I/app/src/segment
gcc -c -o /tmp/replay_fence.o /app/src/segment/replay_fence.c -I/app/src/segment
gcc -c -o /tmp/compat.o /app/src/segment/compat_stub.c -I/app/src/segment
rm -f /app/libsegment.a
ar rcs /app/libsegment.a /tmp/xmit.o /tmp/replay_fence.o /tmp/compat.o

export CGO_ENABLED=1
cd /app
go build -buildvcs=false -trimpath -o /app/bin/harness ./cmd/harness
mkdir -p /app/output
/app/bin/harness -output /app/output/slice_session_report.json

cd "${SOL_DIR}"
go run . smoke

exit 0
