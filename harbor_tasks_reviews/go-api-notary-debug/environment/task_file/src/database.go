package main

import (
	"database/sql"
	"log"
	"time"

	_ "modernc.org/sqlite"
)

func initDB() *sql.DB {
	db, err := sql.Open("sqlite", "/app/notary.db")
	if err != nil { log.Fatal(err) }

	_, err = db.Exec(`
		CREATE TABLE IF NOT EXISTS notaries (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			commission_no TEXT NOT NULL UNIQUE,
			name TEXT NOT NULL,
			doc_category TEXT NOT NULL,
			service_fee REAL NOT NULL,
			max_daily_slots INTEGER NOT NULL DEFAULT 1,
			available_slots INTEGER NOT NULL DEFAULT 0,
			years_commissioned INTEGER NOT NULL DEFAULT 0,
			created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
			updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
		);
		CREATE TABLE IF NOT EXISTS appointments (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			notary_id INTEGER NOT NULL,
			client_name TEXT NOT NULL,
			units INTEGER NOT NULL DEFAULT 1,
			status TEXT NOT NULL DEFAULT 'active',
			due_date TEXT NOT NULL,
			created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
			FOREIGN KEY (notary_id) REFERENCES notaries(id)
		);
	`)
	if err != nil { log.Fatal(err) }
	return db
}

func seedDB(db *sql.DB) {
	var count int
	db.QueryRow("SELECT COUNT(*) FROM notaries").Scan(&count)
	if count > 0 { return }
	now := time.Now().UTC()

	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4001", "Helen Park", "Real Estate", 45.0, 12, 10, 8, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4002", "Isaac Brown", "Real Estate", 50.0, 10, 8, 10, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4003", "Julia Stein", "Real Estate", 48.0, 11, 9, 9, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4004", "Karl Reeves", "Estate Planning", 55.0, 8, 6, 12, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4005", "Laura Pine", "Estate Planning", 58.0, 7, 5, 14, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4006", "Mason Cole", "Power of Attorney", 40.0, 14, 12, 7, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4007", "Nora Vale", "Power of Attorney", 42.0, 13, 11, 8, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4008", "Oscar Lim", "Business Docs", 52.0, 9, 7, 11, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4009", "Petra Frost", "Business Docs", 55.0, 8, 6, 13, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4010", "Quinn Rosso", "Affidavit", 38.0, 15, 13, 6, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4011", "Rosa Mendez", "Affidavit", 40.0, 14, 12, 7, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4012", "Sven Holm", "Mobile Notary", 75.0, 5, 3, 9, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4013", "Tara Knight", "Mobile Notary", 80.0, 4, 2, 11, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4014", "Ulrich Bauer", "Loan Signing", 65.0, 7, 5, 15, now, now)
	db.Exec("INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", "CN-4015", "Vera Thorne", "Loan Signing", 68.0, 6, 4, 16, now, now)

	db.Exec("INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)", 1, "Alice Sign", 2, "active", "2025-08-01", now)
	db.Exec("INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)", 1, "Bob Witness", 1, "active", "2025-08-05", now)
	db.Exec("INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)", 4, "Carol Heir", 1, "active", "2025-07-20", now)
	db.Exec("INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)", 8, "Diana Filer", 1, "returned", "2025-07-10", now)
	db.Exec("INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?)", 12, "Evan Loaner", 1, "active", "2025-08-15", now)
}
