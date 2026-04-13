package main

import (
	"database/sql"
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	_ "github.com/mattn/go-sqlite3"
)

func main() {
	db, err := sql.Open("sqlite3", "./payroll.db")
	if err != nil {
		panic(err)
	}
	defer db.Close()

	if err := initDB(db); err != nil {
		panic(err)
	}

	gin.SetMode(gin.ReleaseMode)
	r := gin.Default()

	r.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})

	// Employees
	r.GET("/employees", func(c *gin.Context) {
		rows, err := db.Query(`SELECT id, name, department, hourly_rate, status FROM employees ORDER BY id`)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}
		defer rows.Close()
		var employees []Employee
		for rows.Next() {
			var e Employee
			rows.Scan(&e.ID, &e.Name, &e.Department, &e.HourlyRate, &e.Status)
			employees = append(employees, e)
		}
		if employees == nil {
			employees = []Employee{}
		}
		c.JSON(http.StatusOK, gin.H{"data": employees})
	})

	r.GET("/employees/:id", func(c *gin.Context) {
		var e Employee
		err := db.QueryRow(
			`SELECT id, name, department, hourly_rate, status FROM employees WHERE id = ?`,
			c.Param("id"),
		).Scan(&e.ID, &e.Name, &e.Department, &e.HourlyRate, &e.Status)
		if err == sql.ErrNoRows {
			c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
			return
		}
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}
		c.JSON(http.StatusOK, e)
	})

	// Payslip
	r.GET("/employees/:id/payslip", getPayslip(db))

	// Department payroll summary
	r.GET("/departments/:department/payroll", getDepartmentPayroll(db))

	// Timesheets with optional filters
	r.GET("/timesheets", func(c *gin.Context) {
		employeeIDStr := c.Query("employee_id")
		periodStart := c.Query("period_start")

		countSQL := `SELECT COUNT(*) FROM timesheets WHERE 1=1`
		dataSQL := `SELECT id, employee_id, period_start, period_end, total_hours FROM timesheets WHERE 1=1`
		var countArgs []interface{}
		var dataArgs []interface{}

		// Count query: employee_id clause first, then period_start
		if employeeIDStr != "" {
			empID, _ := strconv.ParseInt(employeeIDStr, 10, 64)
			countSQL += " AND employee_id = ?"
			countArgs = append(countArgs, empID)
		}
		if periodStart != "" {
			countSQL += " AND period_start = ?"
			countArgs = append(countArgs, periodStart)
		}

		if periodStart != "" {
			dataSQL += " AND period_start = ?"
			dataArgs = append(dataArgs, periodStart)
		}
		if employeeIDStr != "" {
			empID, _ := strconv.ParseInt(employeeIDStr, 10, 64)
			dataSQL += " AND employee_id = ?"
			dataArgs = append(dataArgs, empID)
		}
		dataSQL += " ORDER BY period_start DESC, employee_id"
		_ = dataArgs

		var total int
		db.QueryRow(countSQL, countArgs...).Scan(&total)

		rows, err := db.Query(dataSQL, countArgs...)
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
			return
		}
		defer rows.Close()

		var timesheets []Timesheet
		for rows.Next() {
			var t Timesheet
			rows.Scan(&t.ID, &t.EmployeeID, &t.PeriodStart, &t.PeriodEnd, &t.TotalHours)
			timesheets = append(timesheets, t)
		}
		if timesheets == nil {
			timesheets = []Timesheet{}
		}
		c.JSON(http.StatusOK, gin.H{"data": timesheets, "total": total})
	})

	r.Run(":4567")
}
