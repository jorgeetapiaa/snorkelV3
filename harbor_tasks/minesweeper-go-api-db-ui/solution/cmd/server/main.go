package main

import (
	"fmt"
	"net/http"
	"os"

	"app/db"
	"app/engine"

	"github.com/gin-gonic/gin"
)

func main() {
	if err := db.InitDB(); err != nil {
		fmt.Fprintf(os.Stderr, "init db: %v\n", err)
		os.Exit(1)
	}

	port := os.Getenv("PORT")
	if port == "" {
		port = "5000"
	}

	r := gin.Default()
	r.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})
	r.POST("/games", handleCreateGame)
	r.GET("/games/:gameId", handleGetGame)
	r.GET("/games/:gameId/board", handleGetBoard)
	r.POST("/games/:gameId/reveal", handleReveal)
	r.POST("/games/:gameId/flag", handleFlag)
	r.NoRoute(func(c *gin.Context) {
		c.JSON(http.StatusNotFound, gin.H{"error": "Not found"})
	})

	if err := r.Run("0.0.0.0:" + port); err != nil {
		fmt.Fprintf(os.Stderr, "server: %v\n", err)
		os.Exit(1)
	}
}

func errResp(c *gin.Context, status int, msg string) {
	c.JSON(status, gin.H{"error": msg})
}

func handleCreateGame(c *gin.Context) {
	result := engine.CreateGame()
	gameID, _ := result["gameId"].(string)
	if gameID == "" {
		errResp(c, http.StatusInternalServerError, "failed to create game")
		return
	}
	if err := db.CreateGameRecord(gameID); err != nil {
		// Non-fatal; engine has the game
	}
	c.JSON(http.StatusCreated, result)
}

func handleGetGame(c *gin.Context) {
	gameID := c.Param("gameId")
	status, err := engine.GetGameStatus(gameID)
	if err != nil {
		errResp(c, http.StatusNotFound, "game not found")
		return
	}
	c.JSON(http.StatusOK, status)
}

func handleGetBoard(c *gin.Context) {
	gameID := c.Param("gameId")
	board, err := engine.GetBoard(gameID)
	if err != nil {
		errResp(c, http.StatusNotFound, "game not found")
		return
	}
	c.JSON(http.StatusOK, gin.H{"board": board})
}

func handleReveal(c *gin.Context) {
	gameID := c.Param("gameId")
	var body struct {
		Row int `json:"row"`
		Col int `json:"col"`
	}
	if err := c.ShouldBindJSON(&body); err != nil {
		errResp(c, http.StatusBadRequest, "invalid request body")
		return
	}
	result, err := engine.RevealCell(gameID, body.Row, body.Col)
	if err != nil {
		if err.Error() == "game not found" {
			errResp(c, http.StatusNotFound, "game not found")
			return
		}
		errResp(c, http.StatusBadRequest, err.Error())
		return
	}
	board, _ := engine.GetBoard(gameID)
	resp := gin.H{
		"board":   board,
		"gameOver": result.GameOver,
		"won":     result.Won,
		"lost":    result.Lost,
	}
	c.JSON(http.StatusOK, resp)

	if result.GameOver {
		state := "active"
		if result.Won {
			state = "won"
		} else if result.Lost {
			state = "lost"
		}
		_ = db.UpdateGameState(gameID, state)
	}
}

func handleFlag(c *gin.Context) {
	gameID := c.Param("gameId")
	var body struct {
		Row int `json:"row"`
		Col int `json:"col"`
	}
	if err := c.ShouldBindJSON(&body); err != nil {
		errResp(c, http.StatusBadRequest, "invalid request body")
		return
	}
	err := engine.FlagCell(gameID, body.Row, body.Col)
	if err != nil {
		if err.Error() == "game not found" {
			errResp(c, http.StatusNotFound, "game not found")
			return
		}
		errResp(c, http.StatusBadRequest, err.Error())
		return
	}
	board, _ := engine.GetBoard(gameID)
	c.JSON(http.StatusOK, gin.H{"board": board})
}
