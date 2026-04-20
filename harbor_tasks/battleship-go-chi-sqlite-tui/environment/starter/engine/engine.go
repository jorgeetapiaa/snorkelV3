// Package engine implements the Battleship rules.
//
// Implement the exported functions described in /app/engine-contract.md:
//   - CreateGame() Game
//   - PlaceShips(gameID, playerID string, placements []Placement) error
//   - FireShot(gameID string, row, col int) (ShotResult, error)
package engine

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

// TODO: implement CreateGame, PlaceShips, FireShot per /app/engine-contract.md.
