package db

import (
	"database/sql"
	"os"
	"path/filepath"
	"sync"

	_ "modernc.org/sqlite"
)

const (
	DataDir = "/app/data"
	DBPath  = "/app/data/games.db"
)

var (
	conn *sql.DB
	once sync.Once
)

func getConn() (*sql.DB, error) {
	var err error
	once.Do(func() {
		_ = os.MkdirAll(DataDir, 0755)
		conn, err = sql.Open("sqlite", DBPath)
		if err != nil {
			return
		}
		conn.SetMaxOpenConns(1)
	})
	return conn, err
}

func InitDB() error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec(`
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
	`)
	return err
}

func InsertPlayer(playerID, name string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)", playerID, name)
	return err
}

func CreateGameRecord(gameID, player1ID string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("INSERT INTO games (id, player1_id, player2_id, state) VALUES (?, ?, ?, 'waiting')",
		gameID, player1ID, nil)
	return err
}

func JoinGameRecord(gameID, player2ID string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("UPDATE games SET player2_id = ?, state = ? WHERE id = ?", player2ID, "active", gameID)
	return err
}

type GameRecord struct {
	ID        string
	Player1ID string
	Player2ID sql.NullString
	State     string
}

func GetGameRecord(gameID string) (*GameRecord, error) {
	c, err := getConn()
	if err != nil {
		return nil, err
	}
	var r GameRecord
	var p2 sql.NullString
	err = c.QueryRow("SELECT id, player1_id, player2_id, state FROM games WHERE id = ?", gameID).
		Scan(&r.ID, &r.Player1ID, &p2, &r.State)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	r.Player2ID = p2
	return &r, nil
}

func RecordShot(gameID, shooterID string, row, col int, result string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("INSERT INTO shots (game_id, shooter_id, row, col, result) VALUES (?, ?, ?, ?, ?)",
		gameID, shooterID, row, col, result)
	return err
}

type HistoryEntry struct {
	ShooterID string `json:"shooterId"`
	Row       int    `json:"row"`
	Col       int    `json:"col"`
	Result    string `json:"result"`
}

func GetHistory(gameID string) ([]HistoryEntry, error) {
	c, err := getConn()
	if err != nil {
		return nil, err
	}
	rows, err := c.Query("SELECT shooter_id, row, col, result FROM shots WHERE game_id = ? ORDER BY id ASC", gameID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []HistoryEntry
	for rows.Next() {
		var h HistoryEntry
		if err := rows.Scan(&h.ShooterID, &h.Row, &h.Col, &h.Result); err != nil {
			return nil, err
		}
		out = append(out, h)
	}
	return out, rows.Err()
}

func MarkFinished(gameID string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("UPDATE games SET state = ? WHERE id = ?", "finished", gameID)
	return err
}

func UpdateScores(winnerID, loserID string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec(`INSERT INTO scores (player_id, wins, total_games) VALUES (?, 1, 1)
		ON CONFLICT(player_id) DO UPDATE SET wins = wins + 1, total_games = total_games + 1`, winnerID)
	if err != nil {
		return err
	}
	_, err = c.Exec(`INSERT INTO scores (player_id, wins, total_games) VALUES (?, 0, 1)
		ON CONFLICT(player_id) DO UPDATE SET total_games = total_games + 1`, loserID)
	return err
}

type ScoreEntry struct {
	PlayerID   string `json:"playerId"`
	Name       string `json:"name"`
	Wins       int    `json:"wins"`
	TotalGames int    `json:"totalGames"`
}

func GetScores() ([]ScoreEntry, error) {
	c, err := getConn()
	if err != nil {
		return nil, err
	}
	rows, err := c.Query(`
		SELECT p.id, p.name, COALESCE(s.wins, 0), COALESCE(s.total_games, 0)
		FROM players p
		LEFT JOIN scores s ON s.player_id = p.id
		ORDER BY p.id ASC
	`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []ScoreEntry
	for rows.Next() {
		var s ScoreEntry
		if err := rows.Scan(&s.PlayerID, &s.Name, &s.Wins, &s.TotalGames); err != nil {
			return nil, err
		}
		out = append(out, s)
	}
	return out, rows.Err()
}
