package sim

import (
	"fgslice/internal/bridge"
	"fgslice/pkg/replay"
)

const restartEpoch uint64 = 3
const restartGen uint64 = 2

func rowSegmentOrder() ScenarioRow {
	ok := bridge.LaneProbeA(9, 1)
	return ScenarioRow{ID: "segment_order", PathAligned: ok}
}

func rowRestartTruth() ScenarioRow {
	path := replay.JournalPath()
	var epoch, gen uint64
	if isWarmRestart() {
		var err error
		epoch, gen, err = replay.LoadWarm(path)
		if err != nil {
			return ScenarioRow{ID: "restart_truth", PathAligned: false}
		}
	} else {
		epoch, gen = restartEpoch, restartGen
		if err := replay.Commit(path, epoch, gen); err != nil {
			return ScenarioRow{ID: "restart_truth", PathAligned: false}
		}
		if err := replay.CommitTail(replay.TailPath(), 3, 1); err != nil {
			return ScenarioRow{ID: "restart_truth", PathAligned: false}
		}
	}
	if replay.FenceCommit(epoch) != 0 {
		return ScenarioRow{ID: "restart_truth", PathAligned: false}
	}
	if !replay.FenceMarked(epoch) {
		return ScenarioRow{ID: "restart_truth", PathAligned: false}
	}
	ok := bridge.LaneProbeA(epoch, gen)
	return ScenarioRow{ID: "restart_truth", PathAligned: ok}
}

func rowCrashInject() ScenarioRow {
	ok := bridge.LaneProbeB(3, 7)
	return ScenarioRow{ID: "crash_inject", PathAligned: ok}
}
