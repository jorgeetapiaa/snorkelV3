package sched

import "time"

func SampleStageLatency(start time.Time) int64 {
	return time.Since(start).Nanoseconds()
}
