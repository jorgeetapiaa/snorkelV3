package sim

import (
	"fgslice/pkg/catalog"
)

func RunMatrix(seed uint64, profile string) Summary {
	ladder := catalog.LoadFlipGen()
	rows := []ScenarioRow{}
	rows = append(rows, rowSegmentOrder())
	rows = append(rows, rowRestartTruth())
	rows = append(rows, rowCrashInject())
	rows = append(rows, rowCompletionOrder())
	rows = append(rows, rowReadinessChain())
	rows = append(rows, rowRoutingMode())
	rows = append(rows, rowExportWrap())
	rows = append(rows, rowChildEnv())
	rows = append(rows, rowHousekeepReplay())
	rows = append(rows, rowProfileGen(ladder))
	_ = seed
	_ = profile
	return Summary{Seed: seed, Profile: profile, Scenarios: rows}
}
