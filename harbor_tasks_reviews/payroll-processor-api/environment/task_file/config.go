package main

const (
	OvertimeThreshold  = 40.0   // hours per pay period before overtime kicks in
	OvertimeMultiplier = 1.5    // overtime pay rate multiplier
	FederalTaxRate     = 0.22   // federal income tax rate
	StateTaxRate       = 0.05   // state income tax rate
	FICARate           = 0.0765 // Social Security + Medicare combined rate
	RetirementRate     = 0.05   // 401(k) pre-tax contribution rate
	PayPeriodDays      = 14     // biweekly pay period length in days
)
