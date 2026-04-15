//go:build ignore

package main

import (
	"fmt"
	"os"
	"strings"

	"database/sql"
	_ "github.com/mattn/go-sqlite3"
)

func main() {
	dbPath := os.Getenv("DB_PATH")
	if dbPath == "" {
		dbPath = "data/queue.db"
	}

	d, err := sql.Open("sqlite3", dbPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error opening database: %v\n", err)
		os.Exit(1)
	}
	defer d.Close()

	files := []string{
		"migrations/001_create_tables.sql",
		"migrations/002_seed_data.sql",
		"migrations/003_create_indexes.sql",
	}

	for _, f := range files {
		content, err := os.ReadFile(f)
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error reading %s: %v\n", f, err)
			os.Exit(1)
		}
		statements := strings.Split(string(content), ";")
		for _, stmt := range statements {
			stmt = strings.TrimSpace(stmt)
			if stmt == "" {
				continue
			}
			if _, err := d.Exec(stmt); err != nil {
				fmt.Fprintf(os.Stderr, "Error executing %s: %v\n", f, err)
				os.Exit(1)
			}
		}
	}

	fmt.Println("Database reset successfully")
}
