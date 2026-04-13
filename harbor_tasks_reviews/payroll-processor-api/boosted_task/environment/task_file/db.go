package main

import "database/sql"

func initDB(db *sql.DB) error {
	_, err := db.Exec(`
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
	return err
}
