// Package db is the SQLite persistence layer.
//
// Implement these helpers backed by github.com/mattn/go-sqlite3 against
// /app/data/games.db. Initialize the schema in /app/db-schema.sql idempotently
// before the server handles any request.
package db

// TODO: implement persistence helpers, e.g.
//   InitDB() error
//   InsertPlayer(id, name string) error
//   CreateGameRecord(gameID, player1ID string) error
//   JoinGameRecord(gameID, player2ID string) error
//   GetGameRecord(gameID string) (*GameRecord, error)
//   RecordShot(gameID, shooterID string, row, col int, result string) error
//   GetHistory(gameID string) ([]ShotRow, error)
//   MarkFinished(gameID string) error
//   UpdateScores(winnerID, loserID string) error
//   GetScores() ([]ScoreRow, error)

type GameRecord struct {
	ID        string
	Player1ID string
	Player2ID string
	State     string
}

type ShotRow struct {
	ShooterID string
	Row       int
	Col       int
	Result    string
}

type ScoreRow struct {
	PlayerID   string
	Name       string
	Wins       int
	TotalGames int
}
