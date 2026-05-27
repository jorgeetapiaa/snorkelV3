package sim

var warmRestart bool

// SetWarmRestart toggles journal warm-reload semantics for restart_truth.
func SetWarmRestart(v bool) {
	warmRestart = v
}

func isWarmRestart() bool {
	return warmRestart
}
