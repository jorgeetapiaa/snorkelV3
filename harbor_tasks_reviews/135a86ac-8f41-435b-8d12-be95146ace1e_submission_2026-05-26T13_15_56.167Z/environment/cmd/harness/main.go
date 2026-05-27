package main

import (
	"encoding/json"
	"flag"
	"os"
	"path/filepath"

	"fgslice/pkg/replay"
	"fgslice/pkg/sim"
)

func main() {
	outPath := flag.String("output", "/app/output/slice_session_report.json", "write JSON summary")
	seed := flag.Uint64("seed", 42, "scenario seed")
	prof := flag.String("profile", "default", "matrix profile")
	warm := flag.Bool("warm", false, "reload replay journal before matrix")
	prime := flag.Bool("prime-journal", false, "write cold journal snapshot then exit")
	flag.Parse()

	if *prime {
		if err := replay.Commit(replay.JournalPath(), 3, 2); err != nil {
			panic(err)
		}
		if err := replay.CommitTail(replay.TailPath(), 3, 1); err != nil {
			panic(err)
		}
		return
	}

	if *warm {
		sim.SetWarmRestart(true)
	}

	summary := sim.RunMatrix(*seed, *prof)
	data, err := json.MarshalIndent(summary, "", "  ")
	if err != nil {
		panic(err)
	}
	if err := os.MkdirAll(filepath.Dir(*outPath), 0o755); err != nil {
		panic(err)
	}
	if err := os.WriteFile(*outPath, data, 0o644); err != nil {
		panic(err)
	}
}
