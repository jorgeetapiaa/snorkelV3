package main

import (
	"database/sql"
	"math"
	"net/http"

	"github.com/gin-gonic/gin"
)

func getPayslip(db *sql.DB) gin.HandlerFunc {
	return func(c *gin.Context) {
		empID := c.Param("id")
		periodStart := c.Query("period_start")
		if periodStart == "" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "period_start query param required (YYYY-MM-DD)"})
			return
		}

		var emp Employee
		err := db.QueryRow(
			`SELECT id, name, department, hourly_rate, status FROM employees WHERE id = ?`, empID,
		).Scan(&emp.ID, &emp.Name, &emp.Department, &emp.HourlyRate, &emp.Status)
		if err == sql.ErrNoRows {
			c.JSON(http.StatusNotFound, gin.H{"error": "employee not found"})
			return
		}
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}

		start, err := ParseDate(periodStart)
		if err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "invalid period_start format"})
			return
		}
		end := PayPeriodEnd(start)
		periodEnd := end.Format("2006-01-02")

		var totalHours float64
		err = db.QueryRow(
			`SELECT COALESCE(SUM(total_hours), 0) FROM timesheets
			 WHERE employee_id = ? AND period_start = ?`,
			empID, periodStart,
		).Scan(&totalHours)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}

		regularHours := CalcRegularHours(totalHours)
		overtimeHours := CalcOvertimeHours(totalHours)

		regularPay := math.Round(regularHours*emp.HourlyRate*100) / 100
		overtimePay := math.Round(overtimeHours*emp.HourlyRate*100) / 100

		grossPay := math.Round((regularPay+overtimePay)*100) / 100
		deductions := CalcDeductions(grossPay, regularPay)

		netPay := math.Round((regularPay-deductions.Total)*100) / 100

		c.JSON(http.StatusOK, Payslip{
			EmployeeID:    emp.ID,
			EmployeeName:  emp.Name,
			PeriodStart:   periodStart,
			PeriodEnd:     periodEnd,
			RegularHours:  regularHours,
			OvertimeHours: overtimeHours,
			RegularPay:    regularPay,
			OvertimePay:   overtimePay,
			GrossPay:      grossPay,
			Deductions:    deductions,
			NetPay:        netPay,
		})
	}
}

func getDepartmentPayroll(db *sql.DB) gin.HandlerFunc {
	return func(c *gin.Context) {
		dept := c.Param("department")
		periodStart := c.Query("period_start")
		if periodStart == "" {
			c.JSON(http.StatusBadRequest, gin.H{"error": "period_start query param required"})
			return
		}

		rows, err := db.Query(
			`SELECT e.id, e.name, e.hourly_rate, COALESCE(t.total_hours, 0)
			 FROM employees e
			 LEFT JOIN timesheets t ON e.id = t.employee_id AND t.period_start = ?
			 WHERE e.department = ? AND e.status = 'active'`,
			periodStart, dept,
		)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}
		defer rows.Close()

		var totalGross, totalNet float64
		count := 0
		for rows.Next() {
			var id int64
			var name string
			var hourlyRate, hours float64
			if err := rows.Scan(&id, &name, &hourlyRate, &hours); err != nil {
				continue
			}
			reg := CalcRegularHours(hours)
			ot := CalcOvertimeHours(hours)
			regPay := math.Round(reg*hourlyRate*100) / 100
			otPay := math.Round(ot*hourlyRate*OvertimeMultiplier*100) / 100
			gross := math.Round((regPay+otPay)*100) / 100
			ded := CalcDeductions(gross, regPay)
			net := math.Round((gross-ded.Total)*100) / 100
			totalGross += gross
			totalNet += net
			count++
		}

		c.JSON(http.StatusOK, DeptPayroll{
			Department:    dept,
			EmployeeCount: count,
			TotalGross:    math.Round(totalGross*100) / 100,
			TotalNet:      math.Round(totalNet*100) / 100,
		})
	}
}
