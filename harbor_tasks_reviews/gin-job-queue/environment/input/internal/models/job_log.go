package models

import (
	"gin-job-queue/internal/db"
)

type JobLog struct {
	ID        int    `json:"id"`
	JobID     int    `json:"job_id"`
	Message   string `json:"message"`
	Level     string `json:"level"`
	CreatedAt string `json:"created_at"`
}

func GetLogsByJobID(jobID int) ([]JobLog, error) {
	d := db.GetDB()
	rows, err := d.Query("SELECT id, job_id, message, level, created_at FROM job_logs WHERE job_id = ? ORDER BY created_at", jobID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var logs []JobLog
	for rows.Next() {
		var l JobLog
		if err := rows.Scan(&l.ID, &l.JobID, &l.Message, &l.Level, &l.CreatedAt); err != nil {
			return nil, err
		}
		logs = append(logs, l)
	}

	if logs == nil {
		logs = []JobLog{}
	}

	return logs, nil
}

func CreateJobLog(jobID int, message, level string) (*JobLog, error) {
	d := db.GetDB()
	if level == "" {
		level = "info"
	}

	result, err := d.Exec("INSERT INTO job_logs (job_id, message, level) VALUES (?, ?, ?)", jobID, message, level)
	if err != nil {
		return nil, err
	}

	id, _ := result.LastInsertId()
	var l JobLog
	err = d.QueryRow("SELECT id, job_id, message, level, created_at FROM job_logs WHERE id = ?", id).
		Scan(&l.ID, &l.JobID, &l.Message, &l.Level, &l.CreatedAt)
	if err != nil {
		return nil, err
	}
	return &l, nil
}
