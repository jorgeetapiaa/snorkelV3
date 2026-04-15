package models

import (
	"database/sql"
	"fmt"
	"gin-job-queue/internal/db"
	"strings"
	"time"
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

func ListJobs(page, limit int, status, priority string) (*JobListResult, error) {
	d := db.GetDB()
	where := "WHERE 1=1"
	args := []interface{}{}

	if status != "" {
		where += " AND stat = ?"
		args = append(args, status)
	}
	if priority != "" {
		where += " AND priority = ?"
		args = append(args, priority)
	}

	var total int
	countSQL := fmt.Sprintf("SELECT COUNT(*) FROM jobs %s", where)
	if err := d.QueryRow(countSQL, args...).Scan(&total); err != nil {
		return nil, err
	}

	offset := page * limit
	query := fmt.Sprintf(
		"SELECT id, title, payload, priority, status, assigned_to, created_at, started_at, completed_at, error_message FROM jobs %s ORDER BY created_at DESC LIMIT ? OFFSET ?",
		where,
	)
	args = append(args, limit, offset)

	rows, err := d.Query(query, args...)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var jobs []Job
	for rows.Next() {
		var j Job
		var payload, startedAt, completedAt, errorMsg sql.NullString
		var assignedTo sql.NullInt64
		if err := rows.Scan(&j.ID, &j.Title, &payload, &j.Priority, &j.Status, &assignedTo, &j.CreatedAt, &startedAt, &completedAt, &errorMsg); err != nil {
			return nil, err
		}
		if payload.Valid {
			j.Payload = &payload.String
		}
		if assignedTo.Valid {
			aid := int(assignedTo.Int64)
			j.AssignedTo = &aid
		}
		if startedAt.Valid {
			j.StartedAt = &startedAt.String
		}
		if completedAt.Valid {
			j.CompletedAt = &completedAt.String
		}
		if errorMsg.Valid {
			j.ErrorMessage = &errorMsg.String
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

func GetJobByID(id int) (*Job, error) {
	d := db.GetDB()
	var j Job
	var payload, startedAt, completedAt, errorMsg sql.NullString
	var assignedTo sql.NullInt64
	err := d.QueryRow(
		"SELECT id, title, payload, priority, status, assigned_to, created_at, started_at, completed_at, error_message FROM jobs WHERE id = ?", id,
	).Scan(&j.ID, &j.Title, &payload, &j.Priority, &j.Status, &assignedTo, &j.CreatedAt, &startedAt, &completedAt, &errorMsg)
	if err != nil {
		return nil, err
	}
	if payload.Valid {
		j.Payload = &payload.String
	}
	if assignedTo.Valid {
		aid := int(assignedTo.Int64)
		j.AssignedTo = &aid
	}
	if startedAt.Valid {
		j.StartedAt = &startedAt.String
	}
	if completedAt.Valid {
		j.CompletedAt = &completedAt.String
	}
	if errorMsg.Valid {
		j.ErrorMessage = &errorMsg.String
	}
	return &j, nil
}

func CreateJob(title string, payload *string, priority string) (*Job, error) {
	d := db.GetDB()
	if priority == "" {
		priority = "normal"
	}
	now := time.Now().UTC().Format("2006-01-02 15:04:05")
	var p interface{}
	if payload != nil {
		p = *payload
	}
	result, err := d.Exec(
		"INSERT INTO jobs (title, payload, priority, status, created_at) VALUES (?, ?, ?, 'pending', ?)",
		title, p, priority, now,
	)
	if err != nil {
		return nil, err
	}
	id, _ := result.LastInsertId()
	return GetJobByID(int(id))
}

func UpdateJob(id int, fields map[string]interface{}) (*Job, error) {
	d := db.GetDB()
	setClauses := []string{}
	args := []interface{}{}

	for key, val := range fields {
		switch key {
		case "status", "title", "priority", "payload", "error_message":
			setClauses = append(setClauses, fmt.Sprintf("%s = ?", key))
			args = append(args, val)
		case "assigned_to":
			setClauses = append(setClauses, "assigned_to = ?")
			args = append(args, val)
		}
	}

	if len(setClauses) == 0 {
		return GetJobByID(id)
	}

	args = append(args, id)
	query := fmt.Sprintf("UPDATE jobs SET %s WHERE id = ?", strings.Join(setClauses, ", "))
	if _, err := d.Exec(query, args...); err != nil {
		return nil, err
	}
	return GetJobByID(id)
}

func DeleteJob(id int) error {
	d := db.GetDB()
	_, err := d.Exec("DELETE FROM jobs WHERE id = ?", id)
	return err
}
