package db

import (
	"database/sql"
	"os"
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
		CREATE TABLE IF NOT EXISTS games (
			id TEXT PRIMARY KEY,
			state TEXT NOT NULL
		);
	`)
	return err
}

func CreateGameRecord(gameID string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("INSERT INTO games (id, state) VALUES (?, 'active')", gameID)
	return err
}

func UpdateGameState(gameID, state string) error {
	c, err := getConn()
	if err != nil {
		return err
	}
	_, err = c.Exec("UPDATE games SET state = ? WHERE id = ?", state, gameID)
	return err
}

func GameExists(gameID string) (bool, error) {
	c, err := getConn()
	if err != nil {
		return false, err
	}
	var count int
	err = c.QueryRow("SELECT COUNT(*) FROM games WHERE id = ?", gameID).Scan(&count)
	if err != nil {
		return false, err
	}
	return count > 0, nil
}
