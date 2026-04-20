#!/usr/bin/env bash
# Milestone 1: Game engine, SQLite persistence, chi HTTP server.

set -euo pipefail
mkdir -p /app /app/data /app/output
mkdir -p /app/engine /app/db /app/cmd/server

cat > /app/engine/engine.go << 'ENGINE'
package engine

import (
	"errors"
	"fmt"
	"sort"
	"sync"
	"sync/atomic"
	"time"
)

const Size = 10

var Fleet = []int{5, 4, 3, 3, 2}

type Placement struct {
	Row         int    `json:"row"`
	Col         int    `json:"col"`
	Length      int    `json:"length"`
	Orientation string `json:"orientation"`
}

type Game struct {
	ID string `json:"id"`
}

type ShotResult struct {
	Result   string `json:"result"`
	GameOver bool   `json:"game_over"`
	Winner   string `json:"winner"`
}

type internalGame struct {
	id          string
	boards      map[string][][]int
	shipCells   map[string][][][2]int
	sides       []string
	currentTurn string
	gameOver    bool
	winner      string
}

var (
	mu    sync.Mutex
	games = map[string]*internalGame{}
	idSeq uint64
)

func randomID() string {
	n := atomic.AddUint64(&idSeq, 1)
	return fmt.Sprintf("g_%d_%d", time.Now().UnixNano(), n)
}

func CreateGame() Game {
	mu.Lock()
	defer mu.Unlock()
	id := randomID()
	games[id] = &internalGame{
		id:        id,
		boards:    map[string][][]int{},
		shipCells: map[string][][][2]int{},
	}
	return Game{ID: id}
}

func getGame(id string) (*internalGame, error) {
	g, ok := games[id]
	if !ok {
		return nil, errors.New("Game not found")
	}
	return g, nil
}

func CurrentTurn(gameID string) (string, error) {
	mu.Lock()
	defer mu.Unlock()
	g, err := getGame(gameID)
	if err != nil {
		return "", err
	}
	return g.currentTurn, nil
}

func cells(row, col, length int, orientation string) [][2]int {
	out := make([][2]int, 0, length)
	for i := 0; i < length; i++ {
		if orientation == "horizontal" {
			out = append(out, [2]int{row, col + i})
		} else {
			out = append(out, [2]int{row + i, col})
		}
	}
	return out
}

func inBounds(r, c int) bool {
	return r >= 0 && r < Size && c >= 0 && c < Size
}

func PlaceShips(gameID, playerID string, placements []Placement) error {
	mu.Lock()
	defer mu.Unlock()
	g, err := getGame(gameID)
	if err != nil {
		return err
	}
	if len(placements) != len(Fleet) {
		return errors.New("Invalid fleet")
	}
	expected := append([]int(nil), Fleet...)
	sort.Sort(sort.Reverse(sort.IntSlice(expected)))
	got := make([]int, len(placements))
	for i, p := range placements {
		got[i] = p.Length
	}
	sort.Sort(sort.Reverse(sort.IntSlice(got)))
	for i := range expected {
		if got[i] != expected[i] {
			return errors.New("Invalid fleet lengths")
		}
	}

	board := make([][]int, Size)
	for i := range board {
		board[i] = make([]int, Size)
	}
	allShipCells := make([][][2]int, 0, len(placements))
	for idx, p := range placements {
		orient := p.Orientation
		if orient == "" {
			orient = "horizontal"
		}
		if orient != "horizontal" && orient != "vertical" {
			return errors.New("Invalid orientation")
		}
		shipCells := cells(p.Row, p.Col, p.Length, orient)
		for _, rc := range shipCells {
			r, c := rc[0], rc[1]
			if !inBounds(r, c) {
				return errors.New("Out of bounds")
			}
			if board[r][c] != 0 {
				return errors.New("Overlap")
			}
			board[r][c] = idx + 1
		}
		allShipCells = append(allShipCells, shipCells)
	}

	for _, ship := range allShipCells {
		for _, rc := range ship {
			r, c := rc[0], rc[1]
			for dr := -1; dr <= 1; dr++ {
				for dc := -1; dc <= 1; dc++ {
					if dr == 0 && dc == 0 {
						continue
					}
					nr, nc := r+dr, c+dc
					if !inBounds(nr, nc) {
						continue
					}
					if board[nr][nc] == 0 {
						continue
					}
					found := false
					for _, sc := range ship {
						if sc[0] == nr && sc[1] == nc {
							found = true
							break
						}
					}
					if !found {
						return errors.New("Ships cannot touch")
					}
				}
			}
		}
	}

	already := false
	for _, s := range g.sides {
		if s == playerID {
			already = true
			break
		}
	}
	if !already {
		if len(g.sides) >= 2 {
			return errors.New("Game full")
		}
		g.sides = append(g.sides, playerID)
		if len(g.sides) == 2 {
			g.currentTurn = g.sides[0]
		}
	}
	g.boards[playerID] = board
	g.shipCells[playerID] = allShipCells
	return nil
}

func FireShot(gameID string, row, col int) (ShotResult, error) {
	mu.Lock()
	defer mu.Unlock()
	g, err := getGame(gameID)
	if err != nil {
		return ShotResult{}, err
	}
	if g.gameOver {
		return ShotResult{}, errors.New("Game already finished")
	}
	if !inBounds(row, col) {
		return ShotResult{}, errors.New("Out of bounds")
	}
	if g.currentTurn == "" || len(g.sides) != 2 {
		return ShotResult{}, errors.New("Both players must place ships before shooting")
	}
	shooter := g.currentTurn
	target := g.sides[0]
	if shooter == g.sides[0] {
		target = g.sides[1]
	}
	board, ok := g.boards[target]
	if !ok {
		return ShotResult{}, errors.New("Both players must place ships before shooting")
	}
	if board[row][col] < 0 {
		return ShotResult{}, errors.New("Cell already shot")
	}

	result := "miss"
	if board[row][col] > 0 {
		shipIdx := board[row][col] - 1
		board[row][col] = -board[row][col]
		ship := g.shipCells[target][shipIdx]
		sunk := true
		for _, rc := range ship {
			if board[rc[0]][rc[1]] >= 0 {
				sunk = false
				break
			}
		}
		if sunk {
			result = "sink"
		} else {
			result = "hit"
		}
		all := true
		for _, s := range g.shipCells[target] {
			for _, rc := range s {
				if board[rc[0]][rc[1]] >= 0 {
					all = false
					break
				}
			}
			if !all {
				break
			}
		}
		if all {
			g.gameOver = true
			g.winner = shooter
		}
	} else {
		board[row][col] = -999
	}

	g.currentTurn = target
	return ShotResult{
		Result:   result,
		GameOver: g.gameOver,
		Winner:   g.winner,
	}, nil
}
ENGINE

cat > /app/db/db.go << 'DBGO'
package db

import (
	"database/sql"
	"os"
	"sync"

	_ "github.com/mattn/go-sqlite3"
)

const (
	DataDir = "/app/data"
	DBPath  = "/app/data/games.db"
)

var (
	once sync.Once
	pool *sql.DB
	err  error
)

func get() (*sql.DB, error) {
	once.Do(func() {
		if mkErr := os.MkdirAll(DataDir, 0o755); mkErr != nil {
			err = mkErr
			return
		}
		pool, err = sql.Open("sqlite3", DBPath+"?_busy_timeout=5000")
		if err != nil {
			return
		}
		_, err = pool.Exec(`PRAGMA journal_mode=WAL`)
	})
	return pool, err
}

func InitDB() error {
	d, err := get()
	if err != nil {
		return err
	}
	schema := `
CREATE TABLE IF NOT EXISTS players (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS games (
  id TEXT PRIMARY KEY,
  player1_id TEXT NOT NULL,
  player2_id TEXT,
  state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  game_id TEXT NOT NULL,
  shooter_id TEXT NOT NULL,
  row INTEGER NOT NULL,
  col INTEGER NOT NULL,
  result TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scores (
  player_id TEXT PRIMARY KEY,
  wins INTEGER NOT NULL DEFAULT 0,
  total_games INTEGER NOT NULL DEFAULT 0
);
`
	_, err = d.Exec(schema)
	return err
}

type GameRecord struct {
	ID        string
	Player1ID string
	Player2ID sql.NullString
	State     string
}

type ShotRow struct {
	ShooterID string `json:"shooterId"`
	Row       int    `json:"row"`
	Col       int    `json:"col"`
	Result    string `json:"result"`
}

type ScoreRow struct {
	PlayerID   string `json:"playerId"`
	Name       string `json:"name"`
	Wins       int    `json:"wins"`
	TotalGames int    `json:"totalGames"`
}

func InsertPlayer(id, name string) error {
	d, err := get()
	if err != nil {
		return err
	}
	_, err = d.Exec(`INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)`, id, name)
	return err
}

func CreateGameRecord(gameID, player1ID string) error {
	d, err := get()
	if err != nil {
		return err
	}
	_, err = d.Exec(`INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, NULL, 'waiting')`, gameID, player1ID)
	return err
}

func JoinGameRecord(gameID, player2ID string) error {
	d, err := get()
	if err != nil {
		return err
	}
	_, err = d.Exec(`UPDATE games SET player2_id = ?, state = 'active' WHERE id = ?`, player2ID, gameID)
	return err
}

func GetGameRecord(gameID string) (*GameRecord, error) {
	d, err := get()
	if err != nil {
		return nil, err
	}
	row := d.QueryRow(`SELECT id, player1_id, player2_id, state FROM games WHERE id = ?`, gameID)
	gr := &GameRecord{}
	if err := row.Scan(&gr.ID, &gr.Player1ID, &gr.Player2ID, &gr.State); err != nil {
		if err == sql.ErrNoRows {
			return nil, nil
		}
		return nil, err
	}
	return gr, nil
}

func RecordShot(gameID, shooterID string, row, col int, result string) error {
	d, err := get()
	if err != nil {
		return err
	}
	_, err = d.Exec(`INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)`, gameID, shooterID, row, col, result)
	return err
}

func GetHistory(gameID string) ([]ShotRow, error) {
	d, err := get()
	if err != nil {
		return nil, err
	}
	rows, err := d.Query(`SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC`, gameID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	out := []ShotRow{}
	for rows.Next() {
		var s ShotRow
		if err := rows.Scan(&s.ShooterID, &s.Row, &s.Col, &s.Result); err != nil {
			return nil, err
		}
		out = append(out, s)
	}
	return out, rows.Err()
}

func MarkFinished(gameID string) error {
	d, err := get()
	if err != nil {
		return err
	}
	_, err = d.Exec(`UPDATE games SET state = 'finished' WHERE id = ?`, gameID)
	return err
}

func UpdateScores(winnerID, loserID string) error {
	d, err := get()
	if err != nil {
		return err
	}
	if _, err := d.Exec(`INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
		ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1`, winnerID); err != nil {
		return err
	}
	if _, err := d.Exec(`INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
		ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1`, loserID); err != nil {
		return err
	}
	return nil
}

func GetScores() ([]ScoreRow, error) {
	d, err := get()
	if err != nil {
		return nil, err
	}
	rows, err := d.Query(`SELECT p.id, p.name, COALESCE(s.wins, 0), COALESCE(s.total_games, 0)
		FROM players p LEFT JOIN scores s ON s.player_id = p.id ORDER BY p.id ASC`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	out := []ScoreRow{}
	for rows.Next() {
		var r ScoreRow
		if err := rows.Scan(&r.PlayerID, &r.Name, &r.Wins, &r.TotalGames); err != nil {
			return nil, err
		}
		out = append(out, r)
	}
	return out, rows.Err()
}
DBGO

cat > /app/cmd/server/main.go << 'SERVER'
package main

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"os"

	"github.com/go-chi/chi/v5"

	"app/db"
	"app/engine"
)

func writeJSON(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}

func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]any{"error": msg})
}

func randomPlayerID() string {
	b := make([]byte, 8)
	_, _ = rand.Read(b)
	return "pl_" + hex.EncodeToString(b)
}

func sideForPlayer(record *db.GameRecord, playerID string) string {
	if record == nil {
		return ""
	}
	if record.Player1ID == playerID {
		return "p1"
	}
	if record.Player2ID.Valid && record.Player2ID.String == playerID {
		return "p2"
	}
	return ""
}

func sideToPlayer(record *db.GameRecord, side string) string {
	if record == nil {
		return ""
	}
	if side == "p1" {
		return record.Player1ID
	}
	if record.Player2ID.Valid {
		return record.Player2ID.String
	}
	return ""
}

func main() {
	if err := db.InitDB(); err != nil {
		fmt.Fprintln(os.Stderr, "db init:", err)
		os.Exit(1)
	}

	r := chi.NewRouter()

	r.Get("/health", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, 200, map[string]any{"status": "ok"})
	})

	r.Post("/register", func(w http.ResponseWriter, req *http.Request) {
		var body struct{ Name string `json:"name"` }
		_ = json.NewDecoder(req.Body).Decode(&body)
		if body.Name == "" {
			body.Name = "Player"
		}
		id := randomPlayerID()
		if err := db.InsertPlayer(id, body.Name); err != nil {
			writeError(w, 500, err.Error())
			return
		}
		writeJSON(w, 201, map[string]any{"playerId": id, "name": body.Name})
	})

	r.Post("/games", func(w http.ResponseWriter, req *http.Request) {
		var body struct{ PlayerID string `json:"playerId"` }
		_ = json.NewDecoder(req.Body).Decode(&body)
		if body.PlayerID == "" {
			writeError(w, 400, "playerId required")
			return
		}
		_ = db.InsertPlayer(body.PlayerID, body.PlayerID)
		game := engine.CreateGame()
		if err := db.CreateGameRecord(game.ID, body.PlayerID); err != nil {
			writeError(w, 500, err.Error())
			return
		}
		writeJSON(w, 201, map[string]any{
			"gameId":   game.ID,
			"playerId": body.PlayerID,
			"status":   "waiting",
		})
	})

	r.Post("/games/{gameId}/join", func(w http.ResponseWriter, req *http.Request) {
		gameID := chi.URLParam(req, "gameId")
		var body struct{ PlayerID string `json:"playerId"` }
		_ = json.NewDecoder(req.Body).Decode(&body)
		if body.PlayerID == "" {
			writeError(w, 400, "playerId required")
			return
		}
		record, err := db.GetGameRecord(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		if record == nil {
			writeError(w, 404, "Game not found")
			return
		}
		if record.Player2ID.Valid {
			writeError(w, 400, "Game full")
			return
		}
		_ = db.InsertPlayer(body.PlayerID, body.PlayerID)
		if err := db.JoinGameRecord(gameID, body.PlayerID); err != nil {
			writeError(w, 500, err.Error())
			return
		}
		writeJSON(w, 200, map[string]any{"gameId": gameID, "status": "active"})
	})

	r.Post("/games/{gameId}/place", func(w http.ResponseWriter, req *http.Request) {
		gameID := chi.URLParam(req, "gameId")
		var body struct {
			PlayerID string             `json:"playerId"`
			Ships    []engine.Placement `json:"ships"`
		}
		if err := json.NewDecoder(req.Body).Decode(&body); err != nil {
			writeError(w, 400, "invalid json")
			return
		}
		if body.PlayerID == "" || body.Ships == nil {
			writeError(w, 400, "playerId and ships required")
			return
		}
		record, err := db.GetGameRecord(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		side := sideForPlayer(record, body.PlayerID)
		if record == nil || side == "" {
			writeError(w, 404, "Game or player not found")
			return
		}
		if err := engine.PlaceShips(gameID, side, body.Ships); err != nil {
			writeError(w, 400, err.Error())
			return
		}
		writeJSON(w, 200, map[string]any{"ok": true})
	})

	r.Post("/games/{gameId}/shots", func(w http.ResponseWriter, req *http.Request) {
		gameID := chi.URLParam(req, "gameId")
		var body struct {
			PlayerID string `json:"playerId"`
			Row      *int   `json:"row"`
			Col      *int   `json:"col"`
		}
		if err := json.NewDecoder(req.Body).Decode(&body); err != nil {
			writeError(w, 400, "invalid json")
			return
		}
		if body.PlayerID == "" || body.Row == nil || body.Col == nil {
			writeError(w, 400, "playerId, row, col required")
			return
		}
		record, err := db.GetGameRecord(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		side := sideForPlayer(record, body.PlayerID)
		if record == nil || side == "" {
			writeError(w, 404, "Game or player not found")
			return
		}
		turn, err := engine.CurrentTurn(gameID)
		if err != nil {
			writeError(w, 400, err.Error())
			return
		}
		if turn != side {
			writeError(w, 400, "Not your turn")
			return
		}
		shot, err := engine.FireShot(gameID, *body.Row, *body.Col)
		if err != nil {
			writeError(w, 400, err.Error())
			return
		}
		if err := db.RecordShot(gameID, body.PlayerID, *body.Row, *body.Col, shot.Result); err != nil {
			writeError(w, 500, err.Error())
			return
		}
		var winnerPlayerID any
		winnerPlayerID = nil
		if shot.GameOver && shot.Winner != "" {
			winner := sideToPlayer(record, shot.Winner)
			loserSide := "p2"
			if shot.Winner == "p2" {
				loserSide = "p1"
			}
			loser := sideToPlayer(record, loserSide)
			_ = db.UpdateScores(winner, loser)
			_ = db.MarkFinished(gameID)
			winnerPlayerID = winner
		}
		writeJSON(w, 200, map[string]any{
			"result":   shot.Result,
			"gameOver": shot.GameOver,
			"winner":   winnerPlayerID,
		})
	})

	r.Get("/games/{gameId}", func(w http.ResponseWriter, req *http.Request) {
		gameID := chi.URLParam(req, "gameId")
		record, err := db.GetGameRecord(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		if record == nil {
			writeError(w, 404, "Game not found")
			return
		}
		var p2 any = nil
		if record.Player2ID.Valid {
			p2 = record.Player2ID.String
		}
		writeJSON(w, 200, map[string]any{
			"gameId":    record.ID,
			"status":    record.State,
			"player1Id": record.Player1ID,
			"player2Id": p2,
		})
	})

	r.Get("/games/{gameId}/history", func(w http.ResponseWriter, req *http.Request) {
		gameID := chi.URLParam(req, "gameId")
		record, err := db.GetGameRecord(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		if record == nil {
			writeError(w, 404, "Game not found")
			return
		}
		history, err := db.GetHistory(gameID)
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		writeJSON(w, 200, map[string]any{"gameId": gameID, "history": history})
	})

	r.Get("/scores", func(w http.ResponseWriter, _ *http.Request) {
		scores, err := db.GetScores()
		if err != nil {
			writeError(w, 500, err.Error())
			return
		}
		writeJSON(w, 200, map[string]any{"scores": scores})
	})

	port := os.Getenv("PORT")
	if port == "" {
		port = "5000"
	}
	addr := "0.0.0.0:" + port
	fmt.Fprintln(os.Stderr, "Server listening on", addr)
	if err := http.ListenAndServe(addr, r); err != nil {
		fmt.Fprintln(os.Stderr, "server:", err)
		os.Exit(1)
	}
}
SERVER

cd /app
CGO_ENABLED=1 go build -o /app/server ./cmd/server
