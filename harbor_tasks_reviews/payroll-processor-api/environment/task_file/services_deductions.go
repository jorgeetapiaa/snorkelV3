package main

import "math"

// CalcDeductions computes all payroll deductions for a given gross and regular pay.
// retirement is a pre-tax deduction that reduces federal taxable income.
func CalcDeductions(grossPay, regularPay float64) Deductions {
	retirement := math.Round(grossPay*RetirementRate*100) / 100

	federalTax := math.Round((grossPay+retirement)*FederalTaxRate*100) / 100

	stateTax := math.Round(grossPay*StateTaxRate*100) / 100

	fica := math.Round(regularPay*FICARate*100) / 100

	total := math.Round((federalTax+stateTax+fica+retirement)*100) / 100

	return Deductions{
		FederalTax: federalTax,
		StateTax:   stateTax,
		FICA:       fica,
		Retirement: retirement,
		Total:      total,
	}
}
