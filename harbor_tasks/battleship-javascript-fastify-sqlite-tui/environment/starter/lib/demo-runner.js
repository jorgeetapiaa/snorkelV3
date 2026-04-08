"use strict";

// TODO: implement runDemo — register two players, create/join a game, place
// ships, fire shots via the API, then render the board with the helpers.
//
// Available modules you should use:
//   const { callApi } = require("./api-client");
//   const { registerPath, gamesPath, gameJoinPath, gamePlacePath,
//           gameShotsPath, gameHistoryPath } = require("./api-paths");
//   const { FLEET_P1, FLEET_P2 } = require("./fleet-data");
//   const { createEmptyGrid, formatGrid, updateGridWithShots } = require("./grid");
//   const { displayBoard } = require("./display");
//
// Steps:
//   1. Register two players via POST /register.
//   2. Player 1 creates a game via POST /games.
//   3. Player 2 joins via POST /games/:gameId/join.
//   4. Both players place ships via POST /games/:gameId/place using FLEET_P1
//      and FLEET_P2.
//   5. Fire shots alternating between players until gameOver is true.
//      (Target all cells of FLEET_P2 to guarantee player 1 wins; interleave
//       miss shots for player 2.)
//   6. Fetch game history via GET /games/:gameId/history.
//   7. Build the target grid via createEmptyGrid + updateGridWithShots.
//   8. Render with displayBoard(formatGrid("Battleship - Target Board", grid)).
//   9. Exit with process.exit(0).

async function runDemo() {
  console.error("Demo mode not yet implemented");
  process.exit(1);
}

module.exports = { runDemo };
