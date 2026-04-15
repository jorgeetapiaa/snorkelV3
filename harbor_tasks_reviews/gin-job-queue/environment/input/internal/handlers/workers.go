package handlers

import (
	"net/http"
	"strconv"

	"gin-job-queue/internal/models"

	"github.com/gin-gonic/gin"
)

func ListWorkers(c *gin.Context) {
	result, err := models.ListWorkers()
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, result)
}

func GetWorker(c *gin.Context) {
	id, err := strconv.Atoi(c.Param("id"))
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid id"})
		return
	}

	worker, err := models.GetWorkerByID(id)
	if err != nil {
		c.JSON(http.StatusNotFound, gin.H{"error": "worker not found"})
		return
	}

	c.JSON(http.StatusOK, worker)
}

type CreateWorkerRequest struct {
	Name     string `json:"name" binding:"required"`
	Status   string `json:"status"`
	Capacity int    `json:"capacity"`
}

func CreateWorker(c *gin.Context) {
	var req CreateWorkerRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	worker, err := models.CreateWorker(req.Name, req.Status, req.Capacity)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusCreated, worker)
}
