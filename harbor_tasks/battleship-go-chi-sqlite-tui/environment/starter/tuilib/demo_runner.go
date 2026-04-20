package tuilib

import (
	"errors"
)

// TODO: implement RunDemo — register two players, create/join a game, place
// ships, fire shots via the API, then render the board with the helpers.
//
// Available helpers in this package you should use:
//   tuilib.Call(path, method, body)             — minimal JSON HTTP client
//   tuilib.PathRegister, tuilib.PathGames,
//   tuilib.PathGameJoin, tuilib.PathGamePlace,
//   tuilib.PathGameShots, tuilib.PathGameHistory — route helpers
//   tuilib.FleetP1, tuilib.FleetP2              — scripted placements
//   tuilib.CreateEmptyGrid(),
//   tuilib.UpdateGridWithShots(grid, shots),
//   tuilib.FormatGrid(title, grid)              — board rendering helpers
//   tuilib.DisplayBoard(content)                — tview/stdout renderer
//
// Steps:
//   1. Register two players via POST /register.
//   2. Player 1 creates a game via POST /games.
//   3. Player 2 joins via POST /games/:gameId/join.
//   4. Both players place ships via POST /games/:gameId/place using FleetP1
//      and FleetP2.
//   5. Fire shots alternating between players until gameOver is true.
//      (Target all cells of FleetP2 to guarantee player 1 wins; interleave
//       miss shots for player 2.)
//   6. Fetch game history via GET /games/:gameId/history.
//   7. Build the target grid via CreateEmptyGrid + UpdateGridWithShots.
//   8. Render with DisplayBoard(FormatGrid("Battleship - Target Board", grid)).
//   9. Return nil so the binary exits 0.

func RunDemo() error {
	return errors.New("Demo mode not yet implemented")
}
