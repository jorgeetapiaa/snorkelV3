// Oracle helper: apply layered source fixes, verify intermediate state, smoke JSON.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
)

const (
	xmitPath    = "/app/src/segment/xmit_layer.c"
	fencePath   = "/app/src/segment/replay_fence.c"
	journalPath = "/app/pkg/replay/journal.go"
	tailPath    = "/app/pkg/replay/tail.go"
	schedPath   = "/app/src/sched/bind_workers.go"
	outPath     = "/app/output/slice_session_report.json"
)

var (
	needleXmit = strings.Join([]string{
		"  stage_write(c, a, b);",
		"  raise_hook(c);",
		"  close_durable(c);",
	}, "\n")
	replXmit = strings.Join([]string{
		"  stage_write(c, a, b);",
		"  close_durable(c);",
		"  raise_hook(c);",
	}, "\n")
	needleSched = strings.Join([]string{
		"func rx_stage(pool *PoolStub, h *NotifyRecorder, job Job, ctx interface{}) error {",
		"\tif job.Pin {",
		"\t\tpool.Submit(func() {",
		"\t\t\tstub := Job{Seq: 0, Pin: job.Pin}",
		"\t\t\t_ = h.Notify(stub, ctx)",
		"\t\t})",
		"\t\treturn nil",
		"\t}",
		"\treturn h.Notify(job, ctx)",
		"}",
	}, "\n")
	replSched = strings.Join([]string{
		"func rx_stage(pool *PoolStub, h *NotifyRecorder, job Job, ctx interface{}) error {",
		"\tif job.Pin {",
		"\t\treturn h.Notify(job, ctx)",
		"\t}",
		"\treturn h.Notify(job, ctx)",
		"}",
	}, "\n")
)

func die(err error) {
	fmt.Fprintln(os.Stderr, err)
	os.Exit(1)
}

func readPath(p string) string {
	b, err := os.ReadFile(p)
	if err != nil {
		die(err)
	}
	return string(b)
}

func writePath(p, content string) {
	if err := os.WriteFile(p, []byte(content), 0o644); err != nil {
		die(err)
	}
}

func apply() {
	seg := readPath(xmitPath)
	if strings.Contains(seg, "close_durable(c);\n  raise_hook(c)") {
		// already ordered
	} else if strings.Contains(seg, needleXmit) {
		seg = strings.Replace(seg, needleXmit, replXmit, 1)
		writePath(xmitPath, seg)
	} else {
		die(fmt.Errorf("ordering swap pattern not found in xmit layer"))
	}

	bw := readPath(schedPath)
	if strings.Contains(bw, "stub := Job{Seq: 0") {
		if !strings.Contains(bw, needleSched) {
			die(fmt.Errorf("sched routing pattern not found"))
		}
		bw = strings.Replace(bw, needleSched, replSched, 1)
		writePath(schedPath, bw)
	}

	fence := readPath(fencePath)
	needleFence := "  replay_fence_mark(epoch);\n  return replay_journal_flush(epoch);"
	replFence := strings.Join([]string{
		"  if (replay_journal_flush(epoch) != 0) {",
		"    return -1;",
		"  }",
		"  replay_fence_mark(epoch);",
		"  return 0;",
	}, "\n")
	if strings.Contains(fence, needleFence) {
		fence = strings.Replace(fence, needleFence, replFence, 1)
		writePath(fencePath, fence)
	}

	journal := readPath(journalPath)
	needleJournal := strings.Join([]string{
		"\tep := rec.epoch",
		"\tif rec.gen > 0 && ep > 0 {",
		"\t\tep--",
		"\t}",
		"\treturn ep, rec.gen, nil",
	}, "\n")
	replJournal := strings.Join([]string{
		"\treturn rec.epoch, rec.gen, nil",
	}, "\n")
	if strings.Contains(journal, needleJournal) {
		journal = strings.Replace(journal, needleJournal, replJournal, 1)
		writePath(journalPath, journal)
	}

	tail := readPath(tailPath)
	needleTail := strings.Join([]string{
		"\ttg := rec.tailGen",
		"\tif rec.hydration > 0 && tg > 0 {",
		"\t\ttg--",
		"\t}",
		"\treturn tg, nil",
	}, "\n")
	replTail := strings.Join([]string{
		"\treturn rec.tailGen, nil",
	}, "\n")
	if strings.Contains(tail, needleTail) {
		tail = strings.Replace(tail, needleTail, replTail, 1)
		writePath(tailPath, tail)
	}
}

func verify() {
	seg := readPath(xmitPath)
	if !strings.Contains(seg, "close_durable(c);\n  raise_hook(c)") {
		die(fmt.Errorf("ordering durability not applied"))
	}
	bw := readPath(schedPath)
	if strings.Contains(bw, "stub := Job{Seq: 0") {
		die(fmt.Errorf("sched routing still carries zero sequence stub"))
	}
	fe := readPath("/app/pkg/fragment/block_emit.go")
	for _, token := range []string{"merged[k] = v", "return blobKept", "generations >= markerGen"} {
		if !strings.Contains(fe, token) {
			die(fmt.Errorf("emitter verification missing: %s", token))
		}
	}
	lane := readPath("/app/pkg/sim/matrix_lane.go")
	if !strings.Contains(lane, "LaneProbeB(7, 3)") {
		die(fmt.Errorf("crash window probe ordering not canonical"))
	}
	fence := readPath(fencePath)
	if strings.Contains(fence, "replay_fence_mark(epoch);\n  return replay_journal_flush") {
		die(fmt.Errorf("replay fence ordering not applied"))
	}
	journal := readPath(journalPath)
	if strings.Contains(journal, "ep--") {
		die(fmt.Errorf("warm journal reload still decays epoch"))
	}
	tail := readPath(tailPath)
	if strings.Contains(tail, "tg--") {
		die(fmt.Errorf("replay tail hydration still decays lineage"))
	}
	wrap := readPath("/app/internal/bridge/wrap.go")
	for _, token := range []string{"AllocCtx()", "FreeCtx(ctx)", "InvokeFnQ7(ctx", "SegmentPathOK(ctx)", "CrashWindowOK(ctx)"} {
		if !strings.Contains(wrap, token) {
			die(fmt.Errorf("bridge wrap verification missing: %s", token))
		}
	}
}

type scenarioRow struct {
	ID                  string `json:"id"`
	PathAligned         bool   `json:"path_aligned"`
	FacetsCoherent      bool   `json:"facets_coherent"`
	ExportParity        bool   `json:"export_parity"`
	ReplayRetained      bool   `json:"replay_retained"`
	ProfileDivergenceOK bool   `json:"profile_divergence_ok"`
	RoutingPinnedOK     bool   `json:"routing_pinned_ok"`
	GenerationsRun      int    `json:"generations_run"`
	FlipGeneration      int    `json:"flip_generation"`
}

type recoveryDoc struct {
	Seed      uint64        `json:"seed"`
	Profile   string        `json:"profile"`
	Scenarios []scenarioRow `json:"scenarios"`
}

func smoke() {
	raw, err := os.ReadFile(outPath)
	if err != nil || len(raw) == 0 {
		die(fmt.Errorf("harness output missing"))
	}
	var doc recoveryDoc
	if err := json.Unmarshal(raw, &doc); err != nil {
		die(err)
	}
	if doc.Seed != 42 {
		die(fmt.Errorf("unexpected seed"))
	}
	if doc.Profile != "default" {
		die(fmt.Errorf("unexpected profile"))
	}
	wantOrder := []string{
		"segment_order", "restart_truth", "crash_inject", "completion_order",
		"readiness_chain", "routing_mode", "export_wrap", "child_env",
		"housekeep_replay", "profile_gen",
	}
	if len(doc.Scenarios) != len(wantOrder) {
		die(fmt.Errorf("scenario count mismatch"))
	}
	for i, id := range wantOrder {
		if doc.Scenarios[i].ID != id {
			die(fmt.Errorf("scenario order mismatch at %d", i))
		}
	}
	byID := map[string]scenarioRow{}
	for _, r := range doc.Scenarios {
		byID[r.ID] = r
	}
	if !byID["segment_order"].PathAligned {
		die(fmt.Errorf("segment_order path_aligned"))
	}
	if !byID["restart_truth"].PathAligned {
		die(fmt.Errorf("restart_truth path_aligned"))
	}
	if !byID["crash_inject"].PathAligned {
		die(fmt.Errorf("crash_inject path_aligned"))
	}
	if !byID["completion_order"].FacetsCoherent {
		die(fmt.Errorf("completion_order facets_coherent"))
	}
	if !byID["readiness_chain"].FacetsCoherent {
		die(fmt.Errorf("readiness_chain facets_coherent"))
	}
	if !byID["routing_mode"].RoutingPinnedOK {
		die(fmt.Errorf("routing_mode routing_pinned_ok"))
	}
	if !byID["export_wrap"].ExportParity {
		die(fmt.Errorf("export_wrap export_parity"))
	}
	if !byID["child_env"].ExportParity {
		die(fmt.Errorf("child_env export_parity"))
	}
	if !byID["housekeep_replay"].ReplayRetained {
		die(fmt.Errorf("housekeep_replay replay_retained"))
	}
	pg := byID["profile_gen"]
	expect := pg.GenerationsRun >= pg.FlipGeneration
	if pg.ProfileDivergenceOK != expect {
		die(fmt.Errorf("profile_gen profile_divergence_ok"))
	}
	if pg.GenerationsRun != 5 {
		die(fmt.Errorf("profile_gen generations_run"))
	}
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: go run . <apply|verify|smoke>")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "apply":
		apply()
	case "verify":
		verify()
	case "smoke":
		smoke()
	default:
		os.Exit(2)
	}
}
