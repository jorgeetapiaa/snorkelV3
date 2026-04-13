package main

import (
	"database/sql"
	"fmt"
	"log"

	_ "github.com/mattn/go-sqlite3"
)

func main() {
	db, err := sql.Open("sqlite3", "./payroll.db")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	_, err = db.Exec(`
	CREATE TABLE IF NOT EXISTS employees (
		id          INTEGER PRIMARY KEY AUTOINCREMENT,
		name        TEXT NOT NULL,
		department  TEXT NOT NULL,
		hourly_rate REAL NOT NULL,
		status      TEXT NOT NULL DEFAULT 'active'
	);
	CREATE TABLE IF NOT EXISTS timesheets (
		id           INTEGER PRIMARY KEY AUTOINCREMENT,
		employee_id  INTEGER NOT NULL REFERENCES employees(id),
		period_start TEXT NOT NULL,
		period_end   TEXT NOT NULL,
		total_hours  REAL NOT NULL
	);
	`)
	if err != nil {
		log.Fatal(err)
	}

	employees := []struct {
		name       string
		department string
		rate       float64
		status     string
	}{
		{"Alice Morgan", "Engineering", 45.00, "active"},
		{"Bob Chen", "Engineering", 40.00, "active"},
		{"Carol Davis", "Operations", 25.00, "active"},
		{"Dave Wilson", "Operations", 22.00, "active"},
		{"Eve Martinez", "Sales", 30.00, "active"},
		{"Frank Lee", "Sales", 28.00, "active"},
		{"Grace Kim", "HR", 35.00, "active"},
		{"Henry Park", "HR", 32.00, "on_leave"},
	}

	for _, e := range employees {
		_, err := db.Exec(
			`INSERT INTO employees (name, department, hourly_rate, status) VALUES (?, ?, ?, ?)`,
			e.name, e.department, e.rate, e.status,
		)
		if err != nil {
			log.Fatal(err)
		}
	}

	// Current period: 2024-10-07 to 2024-10-20 (14 days)
	timesheets := []struct {
		empID       int
		periodStart string
		periodEnd   string
		hours       float64
	}{
		{1, "2024-10-07", "2024-10-20", 50.0}, // Alice: 10h OT
		{2, "2024-10-07", "2024-10-20", 40.0}, // Bob: no OT
		{3, "2024-10-07", "2024-10-20", 45.0}, // Carol: 5h OT
		{4, "2024-10-07", "2024-10-20", 32.0}, // Dave: part-time, no OT
		{5, "2024-10-07", "2024-10-20", 48.0}, // Eve: 8h OT
		{6, "2024-10-07", "2024-10-20", 40.0}, // Frank: no OT
		{7, "2024-10-07", "2024-10-20", 38.0}, // Grace: no OT
		// Previous period: 2024-09-23 to 2024-10-06
		{1, "2024-09-23", "2024-10-06", 42.0}, // Alice: 2h OT
		{2, "2024-09-23", "2024-10-06", 40.0}, // Bob: no OT
		{3, "2024-09-23", "2024-10-06", 40.0}, // Carol: no OT
	}

	for _, t := range timesheets {
		_, err := db.Exec(
			`INSERT INTO timesheets (employee_id, period_start, period_end, total_hours) VALUES (?, ?, ?, ?)`,
			t.empID, t.periodStart, t.periodEnd, t.hours,
		)
		if err != nil {
			log.Fatal(err)
		}
	}

	fmt.Println("Seed data inserted successfully")
	fmt.Printf("  Employees: %d\n", len(employees))
	fmt.Printf("  Timesheets: %d\n", len(timesheets))
}
