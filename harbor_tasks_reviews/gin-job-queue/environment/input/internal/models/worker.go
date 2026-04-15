package models

import (
	"gin-job-queue/internal/db"
)

type Worker struct {
	ID        int    `json:"id"`
	Name      string `json:"name"`
	Status    string `json:"status"`
	Capacity  int    `json:"capacity"`
	CreatedAt string `json:"created_at"`
}

type WorkerListResult struct {
	Data []Worker `json:"data"`
}

func ListWorkers() (*WorkerListResult, error) {
	d := db.GetDB()
	rows, err := d.Query("SELECT id, name, status, capacity, created_at FROM workers ORDER BY id")
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var workers []Worker
	for rows.Next() {
		var w Worker
		if err := rows.Scan(&w.ID, &w.Name, &w.Status, &w.Capacity, &w.CreatedAt); err != nil {
			return nil, err
		}
		workers = append(workers, w)
	}

	if workers == nil {
		workers = []Worker{}
	}

	return &WorkerListResult{Data: workers}, nil
}

func GetWorkerByID(id int) (*Worker, error) {
	d := db.GetDB()
	var w Worker
	err := d.QueryRow("SELECT id, name, status, capacity, created_at FROM workers WHERE id = ?", id).
		Scan(&w.ID, &w.Name, &w.Status, &w.Capacity, &w.CreatedAt)
	if err != nil {
		return nil, err
	}
	return &w, nil
}

func CreateWorker(name, status string, capacity int) (*Worker, error) {
	d := db.GetDB()
	if status == "" {
		status = "idle"
	}
	if capacity == 0 {
		capacity = 5
	}

	result, err := d.Exec("INSERT INTO workers (name, status, capacity) VALUES (?, ?, ?)", name, status, capacity)
	if err != nil {
		return nil, err
	}

	id, _ := result.LastInsertId()
	return GetWorkerByID(int(id))
}
