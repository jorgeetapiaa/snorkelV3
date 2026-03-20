package main

import (
	"fmt"
	"math/rand"
	"net/http"
	"os"
	"time"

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
	r.POST("/register", handleRegister)
	r.POST("/games", handleCreateGame)
	r.POST("/games/:gameId/join", handleJoinGame)
	r.POST("/games/:gameId/place", handlePlace)
	r.POST("/games/:gameId/shots", handleShots)
	r.GET("/games/:gameId", handleGetGame)
	r.GET("/games/:gameId/history", handleHistory)
	r.GET("/scores", handleScores)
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

func sideForPlayer(rec *db.GameRecord, playerID string) string {
	if rec == nil {
		return ""
	}
	if rec.Player1ID == playerID {
		return "p1"
	}
	if rec.Player2ID.Valid && rec.Player2ID.String == playerID {
		return "p2"
	}
	return ""
}

func sideToPlayer(rec *db.GameRecord, side string) string {
	if rec == nil {
		return ""
	}
	if side == "p1" {
		return rec.Player1ID
	}
	if side == "p2" && rec.Player2ID.Valid {
		return rec.Player2ID.String
	}
	return ""
}

func handleRegister(c *gin.Context) {
	var body struct {
		Name string `json:"name"`
	}
	if err := c.ShouldBindJSON(&body); err != nil {
		body.Name = "Player"
	}
	name := body.Name
	if name == "" {
		name = "Player"
	}
	playerID := fmt.Sprintf("pl_%d_%s", time.Now().UnixMilli(), randStr(9))
	if err := db.InsertPlayer(playerID, name); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	c.JSON(http.StatusCreated, gin.H{"playerId": playerID, "name": name})
}

func randStr(n int) string {
	const chars = "abcdefghijklmnopqrstuvwxyz0123456789"
	b := make([]byte, n)
	for i := range b {
		b[i] = chars[rand.Intn(len(chars))]
	}
	return string(b)
}

func handleCreateGame(c *gin.Context) {
	var body struct {
		PlayerID string `json:"playerId"`
	}
	if err := c.ShouldBindJSON(&body); err != nil || body.PlayerID == "" {
		errResp(c, 400, "playerId required")
		return
	}
	if err := db.InsertPlayer(body.PlayerID, body.PlayerID); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	g := engine.CreateGame()
	gameID, _ := g["id"].(string)
	if err := db.CreateGameRecord(gameID, body.PlayerID); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	c.JSON(http.StatusCreated, gin.H{
		"gameId":   gameID,
		"playerId": body.PlayerID,
		"status":   "waiting",
	})
}

func handleJoinGame(c *gin.Context) {
	gameID := c.Param("gameId")
	var body struct {
		PlayerID string `json:"playerId"`
	}
	if err := c.ShouldBindJSON(&body); err != nil || body.PlayerID == "" {
		errResp(c, 400, "playerId required")
		return
	}
	rec, err := db.GetGameRecord(gameID)
	if err != nil || rec == nil {
		errResp(c, 404, "Game not found")
		return
	}
	if rec.Player2ID.Valid {
		errResp(c, 400, "Game full")
		return
	}
	if err := db.InsertPlayer(body.PlayerID, body.PlayerID); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	if err := db.JoinGameRecord(gameID, body.PlayerID); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	c.JSON(http.StatusOK, gin.H{"gameId": gameID, "status": "active"})
}

func handlePlace(c *gin.Context) {
	gameID := c.Param("gameId")
	var body struct {
		PlayerID string            `json:"playerId"`
		Ships    []engine.Placement `json:"ships"`
	}
	if err := c.ShouldBindJSON(&body); err != nil || body.PlayerID == "" || len(body.Ships) == 0 {
		errResp(c, 400, "playerId and ships required")
		return
	}
	rec, err := db.GetGameRecord(gameID)
	if err != nil || rec == nil {
		errResp(c, 404, "Game or player not found")
		return
	}
	side := sideForPlayer(rec, body.PlayerID)
	if side == "" {
		errResp(c, 404, "Game or player not found")
		return
	}
	if err := engine.PlaceShips(gameID, side, body.Ships); err != nil {
		errResp(c, 400, err.Error())
		return
	}
	c.JSON(http.StatusOK, gin.H{"ok": true})
}

func handleShots(c *gin.Context) {
	gameID := c.Param("gameId")
	var body struct {
		PlayerID string `json:"playerId"`
		Row      *int   `json:"row"`
		Col      *int   `json:"col"`
	}
	if err := c.ShouldBindJSON(&body); err != nil {
		errResp(c, 400, "playerId, row, col required")
		return
	}
	if body.PlayerID == "" || body.Row == nil || body.Col == nil {
		errResp(c, 400, "playerId, row, col required")
		return
	}
	rec, err := db.GetGameRecord(gameID)
	if err != nil || rec == nil {
		errResp(c, 404, "Game or player not found")
		return
	}
	playerSide := sideForPlayer(rec, body.PlayerID)
	if playerSide == "" {
		errResp(c, 404, "Game or player not found")
		return
	}
	gameState, err := engine.GetGame(gameID)
	if err != nil {
		errResp(c, 404, "Game not found")
		return
	}
	ct, _ := gameState["current_turn"].(string)
	if ct != playerSide {
		errResp(c, 400, "Not your turn")
		return
	}
	shotResult, err := engine.FireShot(gameID, *body.Row, *body.Col)
	if err != nil {
		errResp(c, 400, err.Error())
		return
	}
	if err := db.RecordShot(gameID, body.PlayerID, *body.Row, *body.Col, shotResult.Result); err != nil {
		errResp(c, 500, err.Error())
		return
	}
	var winnerPlayerID interface{}
	if shotResult.GameOver && shotResult.Winner != nil {
		winnerPlayerID = sideToPlayer(rec, *shotResult.Winner)
		loserSide := "p2"
		if *shotResult.Winner == "p2" {
			loserSide = "p1"
		}
		loserPlayerID := sideToPlayer(rec, loserSide)
		if wid, ok := winnerPlayerID.(string); ok && wid != "" && loserPlayerID != "" {
			_ = db.UpdateScores(wid, loserPlayerID)
		}
		_ = db.MarkFinished(gameID)
	}
	resp := gin.H{
		"result":   shotResult.Result,
		"gameOver": shotResult.GameOver,
		"winner":   winnerPlayerID,
	}
	c.JSON(http.StatusOK, resp)
}

func handleGetGame(c *gin.Context) {
	gameID := c.Param("gameId")
	rec, err := db.GetGameRecord(gameID)
	if err != nil || rec == nil {
		errResp(c, 404, "Game not found")
		return
	}
	gameState, err := engine.GetGame(gameID)
	if err != nil {
		errResp(c, 404, "Game not found")
		return
	}
	ct, _ := gameState["current_turn"].(string)
	currentTurnPlayer := sideToPlayer(rec, ct)
	p2 := ""
	if rec.Player2ID.Valid {
		p2 = rec.Player2ID.String
	}
	c.JSON(http.StatusOK, gin.H{
		"gameId":      rec.ID,
		"status":      rec.State,
		"player1Id":   rec.Player1ID,
		"player2Id":   p2,
		"currentTurn": currentTurnPlayer,
	})
}

func handleHistory(c *gin.Context) {
	gameID := c.Param("gameId")
	rec, err := db.GetGameRecord(gameID)
	if err != nil || rec == nil {
		errResp(c, 404, "Game not found")
		return
	}
	_ = rec
	history, err := db.GetHistory(gameID)
	if err != nil {
		errResp(c, 500, err.Error())
		return
	}
	c.JSON(http.StatusOK, gin.H{"gameId": gameID, "history": history})
}

func handleScores(c *gin.Context) {
	scores, err := db.GetScores()
	if err != nil {
		errResp(c, 500, err.Error())
		return
	}
	c.JSON(http.StatusOK, gin.H{"scores": scores})
}
