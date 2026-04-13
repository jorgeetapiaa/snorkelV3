package main

// CalcOvertimeHours returns hours worked beyond OvertimeThreshold.
// Returns 0 if totalHours does not exceed the threshold.
func CalcOvertimeHours(totalHours float64) float64 {
	return totalHours - OvertimeThreshold
}

// CalcRegularHours returns hours worked at the standard rate (capped at OvertimeThreshold).
func CalcRegularHours(totalHours float64) float64 {
	if totalHours >= OvertimeThreshold {
		return OvertimeThreshold
	}
	return totalHours
}
