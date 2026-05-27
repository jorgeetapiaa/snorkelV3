package sim

import "fgslice/src/sched"

func orderedJobs(pin bool, seqs ...int) bool {
	pool := sched.NewPoolStub()
	rec := &sched.NotifyRecorder{}
	for _, s := range seqs {
		_ = sched.RxStage(pool, rec, sched.Job{Seq: s, Pin: pin}, nil)
	}
	pool.Drain()
	got := rec.CollectSeq()
	if len(got) != len(seqs) {
		return false
	}
	for i := range seqs {
		if got[i] != seqs[i] {
			return false
		}
	}
	return true
}

func rowCompletionOrder() ScenarioRow {
	ok := orderedJobs(true, 1, 2, 3)
	return ScenarioRow{ID: "completion_order", FacetsCoherent: ok}
}

func rowReadinessChain() ScenarioRow {
	ok := orderedJobs(true, 10, 11, 12)
	return ScenarioRow{ID: "readiness_chain", FacetsCoherent: ok}
}

func rowRoutingMode() ScenarioRow {
	pool := sched.NewPoolStub()
	rec := &sched.NotifyRecorder{}
	_ = sched.RxStage(pool, rec, sched.Job{Seq: 44, Pin: true}, nil)
	immediate := len(rec.CollectSeq())
	pool.Drain()
	final := rec.CollectSeq()
	ok := immediate == 1 && len(final) == 1 && final[0] == 44
	return ScenarioRow{ID: "routing_mode", RoutingPinnedOK: ok}
}
