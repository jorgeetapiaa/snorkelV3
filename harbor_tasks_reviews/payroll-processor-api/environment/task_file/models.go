package main

type Employee struct {
	ID         int64   `json:"id"`
	Name       string  `json:"name"`
	Department string  `json:"department"`
	HourlyRate float64 `json:"hourly_rate"`
	Status     string  `json:"status"`
}

type Timesheet struct {
	ID          int64   `json:"id"`
	EmployeeID  int64   `json:"employee_id"`
	PeriodStart string  `json:"period_start"`
	PeriodEnd   string  `json:"period_end"`
	TotalHours  float64 `json:"total_hours"`
}

type Deductions struct {
	FederalTax float64 `json:"federal_tax"`
	StateTax   float64 `json:"state_tax"`
	FICA       float64 `json:"fica"`
	Retirement float64 `json:"retirement"`
	Total      float64 `json:"total"`
}

type Payslip struct {
	EmployeeID   int64      `json:"employee_id"`
	EmployeeName string     `json:"employee_name"`
	PeriodStart  string     `json:"period_start"`
	PeriodEnd    string     `json:"period_end"`
	RegularHours float64    `json:"regular_hours"`
	OvertimeHours float64   `json:"overtime_hours"`
	RegularPay   float64    `json:"regular_pay"`
	OvertimePay  float64    `json:"overtime_pay"`
	GrossPay     float64    `json:"gross_pay"`
	Deductions   Deductions `json:"deductions"`
	NetPay       float64    `json:"net_pay"`
}

type DeptPayroll struct {
	Department    string  `json:"department"`
	EmployeeCount int     `json:"employee_count"`
	TotalGross    float64 `json:"total_gross"`
	TotalNet      float64 `json:"total_net"`
}
