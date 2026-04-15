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
	Name       string  `json:"name"`
	JobCount   int     `json:"job_count"`
	Capacity   int     `json:"capacity"`
	Utilization float64 `json:"utilization"`
}

type StatsResponse struct {
	StatusCounts       []StatusCount  `json:"status_counts"`
	PriorityCounts     []PriorityCount `json:"priority_counts"`
	QueueDepth         int            `json:"queue_depth"`
	AvgProcessingHours float64        `json:"avg_processing_hours"`
	WorkerUtilization  []WorkerUtil   `json:"worker_utilization"`
	TotalJobs          int            `json:"total_jobs"`
}

func GetStats(c *gin.Context) {
	d := db.GetDB()

	// Status counts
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

	// Priority counts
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

	var queueDepth int
	d.QueryRow("SELECT COUNT(*) FROM jobs").Scan(&queueDepth)

	var avgHours float64
	d.QueryRow(`
		SELECT COALESCE(AVG(
			(julianday(created_at) - julianday(created_at)) * 24
		), 0)
		FROM jobs
	`).Scan(&avgHours)

	// Worker utilization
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
		wu.Utilization = math.Floor(float64(wu.JobCount) / float64(wu.Capacity) * 100)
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
