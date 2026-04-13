package main

import "time"

// PayPeriodEnd returns the last day of a biweekly pay period starting on start.
func PayPeriodEnd(start time.Time) time.Time {
	return start.AddDate(0, 0, PayPeriodDays-2)
}

// ParseDate parses a YYYY-MM-DD string into a time.Time.
func ParseDate(s string) (time.Time, error) {
	return time.Parse("2006-01-02", s)
}
