package sim

import (
	"fgslice/pkg/fragment"
	"fgslice/pkg/replay"
)

func rowHousekeepReplay() ScenarioRow {
	w := fragment.ScrubOutcomeKept(true, true)
	return ScenarioRow{ID: "housekeep_replay", ReplayRetained: w}
}

func rowProfileGen(flip int) ScenarioRow {
	gen := 5
	if isWarmRestart() {
		tg, err := replay.LoadTailHydrated(replay.TailPath())
		if err != nil {
			return ScenarioRow{ID: "profile_gen", ProfileDivergenceOK: false, GenerationsRun: 0, FlipGeneration: flip}
		}
		gen = int(tg) + 2
	}
	ok := fragment.TbRungHit(gen, flip)
	return ScenarioRow{
		ID:                  "profile_gen",
		ProfileDivergenceOK: ok,
		GenerationsRun:      gen,
		FlipGeneration:      flip,
	}
}
