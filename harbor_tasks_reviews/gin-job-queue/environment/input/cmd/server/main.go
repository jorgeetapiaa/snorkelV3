package main

import (
	"log"
	"path/filepath"

	"gin-job-queue/config"
	"gin-job-queue/internal/db"
	"gin-job-queue/internal/handlers"
	"gin-job-queue/internal/middleware"

	"github.com/gin-gonic/gin"
)

func main() {
	cfg := config.Load()

	if err := db.Init(cfg.DBPath); err != nil {
		log.Fatalf("Failed to initialize database: %v", err)
	}
	defer db.Close()

	migrationsDir := filepath.Join(filepath.Dir(cfg.DBPath), "..", "migrations")
	if err := db.RunMigrations(migrationsDir); err != nil {
		log.Fatalf("Failed to run migrations: %v", err)
	}

	gin.SetMode(gin.ReleaseMode)
	r := gin.New()
	r.Use(middleware.Logger())
	r.Use(middleware.Recovery())

	r.GET("/api/health", func(c *gin.Context) {
		c.JSON(200, gin.H{"status": "ok"})
	})

	r.GET("/api/jobs", handlers.ListJobs)
	r.POST("/api/jobs", handlers.CreateJob)
	r.GET("/api/jobs/:id", handlers.GetJob)
	r.PUT("/api/jobs/:id", handlers.UpdateJob)
	r.DELETE("/api/jobs/:id", handlers.DeleteJob)
	r.GET("/api/jobs/:id/logs", handlers.GetJobLogs)
	r.POST("/api/logs", handlers.CreateJobLog)

	r.GET("/api/workers", handlers.ListWorkers)
	r.POST("/api/workers", handlers.CreateWorker)
	r.GET("/api/workers/:id", handlers.GetWorker)

	r.GET("/api/stats", handlers.GetStats)

	log.Printf("Server starting on port %s", cfg.Port)
	if err := r.Run(":" + cfg.Port); err != nil {
		log.Fatalf("Server failed: %v", err)
	}
}
