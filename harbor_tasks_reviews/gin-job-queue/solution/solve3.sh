#!/bin/bash
# Milestone 3: Fix stats (includes M1+M2)
set -e
cd /app

bash /solution/solve2.sh

cat > internal/handlers/stats.go << 'STATSGO'
package handlers

import (
	"math"
	"net/http"

	"gin-job-queue/internal/db"

	"github.com/gin-gonic/gin"
)

type StatusCount struct {
	Status string `json:"status"`
	Count  int    `json:"count"`
}

type PriorityCount struct {
	Priority string `json:"priority"`
	Count    int    `json:"count"`
}

type WorkerUtil struct {
	Name        string  `json:"name"`
	JobCount    int     `json:"job_count"`
	Capacity    int     `json:"capacity"`
	Utilization float64 `json:"utilization"`
}

type StatsResponse struct {
	StatusCounts       []StatusCount   `json:"status_counts"`
	PriorityCounts     []PriorityCount `json:"priority_counts"`
	QueueDepth         int             `json:"queue_depth"`
	AvgProcessingHours float64         `json:"avg_processing_hours"`
	WorkerUtilization  []WorkerUtil    `json:"worker_utilization"`
	TotalJobs          int             `json:"total_jobs"`
}

func GetStats(c *gin.Context) {
	d := db.GetDB()

	statusRows, err := d.Query("SELECT status, COUNT(*) as count FROM jobs GROUP BY status")
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}
	defer statusRows.Close()

	var statusCounts []StatusCount
	for statusRows.Next() {
		var sc StatusCount
		statusRows.Scan(&sc.Status, &sc.Count)
		statusCounts = append(statusCounts, sc)
	}

	prioRows, err := d.Query("SELECT priority, COUNT(*) as count FROM jobs GROUP BY priority")
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}
	defer prioRows.Close()

	var priorityCounts []PriorityCount
	for prioRows.Next() {
		var pc PriorityCount
		prioRows.Scan(&pc.Priority, &pc.Count)
		priorityCounts = append(priorityCounts, pc)
	}

	// Fixed: only count pending jobs for queue depth
	var queueDepth int
	d.QueryRow("SELECT COUNT(*) FROM jobs WHERE status = 'pending'").Scan(&queueDepth)

	// Fixed: use completed_at - started_at for completed jobs only
	var avgHours float64
	d.QueryRow(`
		SELECT COALESCE(AVG(
			(julianday(completed_at) - julianday(started_at)) * 24
		), 0)
		FROM jobs
		WHERE status = 'completed' AND completed_at IS NOT NULL AND started_at IS NOT NULL
	`).Scan(&avgHours)

	var totalJobs int
	d.QueryRow("SELECT COUNT(*) FROM jobs").Scan(&totalJobs)

	utilRows, err := d.Query(`
		SELECT w.name, COUNT(j.id) as job_count, w.capacity
		FROM workers w
		LEFT JOIN jobs j ON j.assigned_to = w.id
		GROUP BY w.id
	`)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}
	defer utilRows.Close()

	var workerUtils []WorkerUtil
	for utilRows.Next() {
		var wu WorkerUtil
		utilRows.Scan(&wu.Name, &wu.JobCount, &wu.Capacity)
		// Fixed: proper rounding
		wu.Utilization = math.Round(float64(wu.JobCount)/float64(wu.Capacity)*10000) / 100
		workerUtils = append(workerUtils, wu)
	}

	if statusCounts == nil {
		statusCounts = []StatusCount{}
	}
	if priorityCounts == nil {
		priorityCounts = []PriorityCount{}
	}
	if workerUtils == nil {
		workerUtils = []WorkerUtil{}
	}

	c.JSON(http.StatusOK, StatsResponse{
		StatusCounts:       statusCounts,
		PriorityCounts:     priorityCounts,
		QueueDepth:         queueDepth,
		AvgProcessingHours: avgHours,
		WorkerUtilization:  workerUtils,
		TotalJobs:          totalJobs,
	})
}
STATSGO

# Rebuild
CGO_ENABLED=1 go build -o /app/bin/server ./cmd/server

echo "Milestone 3 fixes applied."
