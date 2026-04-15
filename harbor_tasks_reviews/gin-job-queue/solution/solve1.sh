#!/bin/bash
# Milestone 1: Fix database schema
set -e
cd /app

cat > migrations/001_create_tables.sql << 'SQL1'
CREATE TABLE IF NOT EXISTS workers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    status TEXT DEFAULT 'idle',
    capacity INTEGER DEFAULT 5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    payload TEXT,
    priority TEXT DEFAULT 'normal',
    status TEXT DEFAULT 'pending',
    assigned_to INTEGER REFERENCES workers(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS job_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    level TEXT DEFAULT 'info',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
);
SQL1

# Fix db.go: enable foreign key enforcement
cat > internal/db/db.go << 'DBGO'
package db

import (
	"database/sql"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	_ "github.com/mattn/go-sqlite3"
)

var database *sql.DB

func GetDB() *sql.DB {
	return database
}

func Init(dbPath string) error {
	dir := filepath.Dir(dbPath)
	if err := os.MkdirAll(dir, 0755); err != nil {
		return err
	}

	var err error
	database, err = sql.Open("sqlite3", dbPath)
	if err != nil {
		return err
	}

	_, err = database.Exec("PRAGMA journal_mode=WAL")
	if err != nil {
		return err
	}

	_, err = database.Exec("PRAGMA foreign_keys=ON")
	if err != nil {
		return err
	}

	return nil
}

func RunMigrations(migrationsDir string) error {
	entries, err := os.ReadDir(migrationsDir)
	if err != nil {
		return fmt.Errorf("reading migrations dir: %w", err)
	}

	var files []string
	for _, e := range entries {
		if !e.IsDir() && strings.HasSuffix(e.Name(), ".sql") {
			files = append(files, e.Name())
		}
	}
	sort.Strings(files)

	for _, f := range files {
		content, err := os.ReadFile(filepath.Join(migrationsDir, f))
		if err != nil {
			return fmt.Errorf("reading %s: %w", f, err)
		}
		_, err = database.Exec(string(content))
		if err != nil {
			return fmt.Errorf("executing %s: %w", f, err)
		}
	}

	return nil
}

func Close() {
	if database != nil {
		database.Close()
	}
}
DBGO

rm -f data/queue.db

# Rebuild
CGO_ENABLED=1 go build -o /app/bin/server ./cmd/server

echo "Milestone 1 fixes applied."
