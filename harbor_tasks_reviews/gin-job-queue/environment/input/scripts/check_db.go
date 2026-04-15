//go:build ignore

package main

import (
	"database/sql"
	"fmt"
	"os"

	_ "github.com/mattn/go-sqlite3"
)

func main() {
	dbPath := os.Getenv("DB_PATH")
	if dbPath == "" {
		dbPath = "data/queue.db"
	}

	d, err := sql.Open("sqlite3", dbPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Failed to open db: %v\n", err)
		os.Exit(1)
	}
	defer d.Close()

	tables := []string{"workers", "jobs", "job_logs"}
	for _, t := range tables {
		var count int
		err := d.QueryRow(fmt.Sprintf("SELECT COUNT(*) FROM %s", t)).Scan(&count)
		if err != nil {
			fmt.Printf("  %s: ERROR - %v\n", t, err)
		} else {
			fmt.Printf("  %s: %d rows\n", t, count)
		}
	}
}
