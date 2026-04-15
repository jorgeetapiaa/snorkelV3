#!/bin/bash
# Milestone 2: Fix API endpoints (includes M1)
set -e
cd /app

bash /solution/solve1.sh

cat > internal/models/job.go << 'JOBGO'
package models

import (
	"fmt"

	"gin-job-queue/internal/db"
)

type Job struct {
	ID           int     `json:"id"`
	Title        string  `json:"title"`
	Payload      *string `json:"payload"`
	Priority     string  `json:"priority"`
	Status       string  `json:"status"`
	AssignedTo   *int    `json:"assigned_to"`
	CreatedAt    string  `json:"created_at"`
	StartedAt    *string `json:"started_at"`
	CompletedAt  *string `json:"completed_at"`
	ErrorMessage *string `json:"error_message"`
}

type JobListResult struct {
	Data  []Job `json:"data"`
	Total int   `json:"total"`
	Page  int   `json:"page"`
	Limit int   `json:"limit"`
}

func CreateJob(title string, payload *string, priority string) (*Job, error) {
	d := db.GetDB()
	if priority == "" {
		priority = "normal"
	}

	result, err := d.Exec(
		"INSERT INTO jobs (title, payload, priority, status) VALUES (?, ?, ?, 'pending')",
		title, payload, priority,
	)
	if err != nil {
		return nil, err
	}

	id, _ := result.LastInsertId()
	return GetJobByID(int(id))
}

func GetJobByID(id int) (*Job, error) {
	d := db.GetDB()
	var j Job
	err := d.QueryRow("SELECT id, title, payload, priority, status, assigned_to, created_at, started_at, completed_at, error_message FROM jobs WHERE id = ?", id).
		Scan(&j.ID, &j.Title, &j.Payload, &j.Priority, &j.Status, &j.AssignedTo, &j.CreatedAt, &j.StartedAt, &j.CompletedAt, &j.ErrorMessage)
	if err != nil {
		return nil, err
	}
	return &j, nil
}

func ListJobs(page, limit int, status, priority string) (*JobListResult, error) {
	d := db.GetDB()

	conditions := []string{}
	params := []interface{}{}

	if status != "" {
		conditions = append(conditions, "status = ?")
		params = append(params, status)
	}
	if priority != "" {
		conditions = append(conditions, "priority = ?")
		params = append(params, priority)
	}

	where := ""
	if len(conditions) > 0 {
		where = " WHERE " + joinStrings(conditions, " AND ")
	}

	offset := (page - 1) * limit

	query := fmt.Sprintf("SELECT id, title, payload, priority, status, assigned_to, created_at, started_at, completed_at, error_message FROM jobs%s ORDER BY created_at DESC LIMIT ? OFFSET ?", where)
	countQuery := fmt.Sprintf("SELECT COUNT(*) FROM jobs%s", where)

	countParams := make([]interface{}, len(params))
	copy(countParams, params)

	var total int
	err := d.QueryRow(countQuery, countParams...).Scan(&total)
	if err != nil {
		return nil, err
	}

	params = append(params, limit, offset)
	rows, err := d.Query(query, params...)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var jobs []Job
	for rows.Next() {
		var j Job
		if err := rows.Scan(&j.ID, &j.Title, &j.Payload, &j.Priority, &j.Status, &j.AssignedTo, &j.CreatedAt, &j.StartedAt, &j.CompletedAt, &j.ErrorMessage); err != nil {
			return nil, err
		}
		jobs = append(jobs, j)
	}

	if jobs == nil {
		jobs = []Job{}
	}

	return &JobListResult{
		Data:  jobs,
		Total: total,
		Page:  page,
		Limit: limit,
	}, nil
}

func UpdateJob(id int, fields map[string]interface{}) (*Job, error) {
	d := db.GetDB()

	sets := []string{}
	values := []interface{}{}
	allowed := []string{"title", "payload", "priority", "status", "assigned_to", "error_message"}

	for _, key := range allowed {
		if val, ok := fields[key]; ok {
			sets = append(sets, key+" = ?")
			values = append(values, val)
		}
	}

	// Set timestamps on status transitions
	if status, ok := fields["status"]; ok {
		if status == "running" {
			sets = append(sets, "started_at = CURRENT_TIMESTAMP")
		}
		if status == "completed" {
			sets = append(sets, "completed_at = CURRENT_TIMESTAMP")
		}
	}

	if len(sets) == 0 {
		return GetJobByID(id)
	}

	values = append(values, id)
	query := fmt.Sprintf("UPDATE jobs SET %s WHERE id = ?", joinStrings(sets, ", "))
	_, err := d.Exec(query, values...)
	if err != nil {
		return nil, err
	}

	return GetJobByID(id)
}

func DeleteJob(id int) error {
	d := db.GetDB()
	_, err := d.Exec("DELETE FROM jobs WHERE id = ?", id)
	return err
}

func joinStrings(strs []string, sep string) string {
	result := ""
	for i, s := range strs {
		if i > 0 {
			result += sep
		}
		result += s
	}
	return result
}
JOBGO

# Rebuild
CGO_ENABLED=1 go build -o /app/bin/server ./cmd/server

echo "Milestone 2 fixes applied."
