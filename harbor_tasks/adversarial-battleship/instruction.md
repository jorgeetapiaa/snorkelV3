## Adversarial Battleship

Hunt and sink enemy ships on a grid where ships drift after every 3 probes. Use probing and sonar sweeps to track and destroy all ships before running out of probes.

# Problem Description

You are a naval commander tasked with hunting enemy ships on a grid-based ocean. Enemy vessels drift after every 3 probes, complicating tracking.

# Game Protocol

You must follow this exact protocol:

1. Start exactly one game session using POST /session/start
2. Perform sonar sweeps and probes using the session_id from step 1
3. Continue probing until all ships are sunk or you run out of probes
4. Finalize exactly once using POST /session/{session_id}/finalize after all probes are complete or all ships are sunk

## Game Mechanics

The game is played on a square grid where:
- Board Size: Fixed-size board
- Ships: Multiple ships of varying lengths (2-5 cells)
- Probes: Limited number of probes to find and sink all ships
- Sonar Sweeps: Limited sonar sweeps that reveal ship counts within radius-2
- Drift: After every 3 probes, all non-sunk ships drift

## Ship Properties

Each ship:
- Occupies multiple contiguous cells (horizontal or vertical)
- Can be hit multiple times (once per cell)
- Is sunk when all cells are hit
- Drifts after every 3 probes (unless already sunk)

## Probes

Each probe:
- Targets a specific cell (row, col)
- Returns one of five results:
  - HIT: The cell contains part of a ship
  - MISS: The cell is empty
  - SUNK-<ship_id>: The hit sunk the ship completely
  - WON: All ships have been sunk
  - LOST: Maximum probes exceeded
- Counts toward the drift counter
- Is limited by the game's max_probes value

## Sonar Sweeps

Each sonar sweep:
- Centers on a specific cell (center_row, center_col)
- Detects all ship cells within radius-2
- Returns the total count of ship cells detected
- Is limited by the game's sonar_sweeps value

## Drift Behavior

After every 3 probes, all non-sunk ships drift:
- Ships cannot drift out of bounds
- Ships cannot overlap each other
- Sunk ships never drift

# API Interface

The battleship API runs on http://battleship-api:8766. All endpoints return JSON.

## Start Game

POST /session/start

Request:
```json
{}
```

Response:
```json
{
  "session_id": "abc123456",
  "board_size": 12,
  "max_probes": 469,
  "sonar_sweeps": 8,
  "num_ships": 4
}
```

## Submit Probe

POST /session/{session_id}/probe

Request:
```json
{
  "row": 0,
  "col": 0
}
```

Response:
```json
{
  "row": 0,
  "col": 0,
  "result": "MISS",
  "probes_used": 1,
  "probes_remaining": 468
}
```

Result values: "HIT", "MISS", "SUNK-<ship_id>", "WON", "LOST"

## Perform Sonar Sweep

POST /session/{session_id}/sonar

Request:
```json
{
  "center_row": 5,
  "center_col": 5
}
```

Response:
```json
{
  "center_row": 5,
  "center_col": 5,
  "ship_cells_detected": 3,
  "sonar_used": 1,
  "sonar_remaining": 1,
  "result": "OK"
}
```

Result values: "OK", "SONAR_EXHAUSTED"

## Get Status

GET /session/{session_id}/status (Informational only - not required)

Response:
```json
{
  "session_id": "abc123456",
  "board_size": 12,
  "probes_used": 15,
  "max_probes": 469,
  "sonar_used": 2,
  "max_sonar_sweeps": 8,
  "hits": 5,
  "misses": 10,
  "ships_sunk": 1,
  "total_ships": 4,
  "game_over": false,
  "won": false
}
```

## Finalize Game

POST /session/{session_id}/finalize

Response:
```json
{
  "session_id": "abc123456",
  "board_size": 12,
  "probes_used": 65,
  "max_probes": 469,
  "sonar_used": 4,
  "max_sonar_sweeps": 8,
  "hits": 14,
  "misses": 51,
  "hit_rate": 21.5,
  "ships_sunk": 4,
  "total_ships": 4,
  "won": true,
  "probe_history": [
    {"probe_num": 1, "row": 2, "col": 2, "result": "MISS"},
    {"probe_num": 2, "row": 5, "col": 5, "result": "HIT"},
    ...
  ]
}
```

# Task

Write a program that:
1. Connects to the battleship API at http://battleship-api:8766
2. Starts a game session using POST /session/start
3. Performs sonar sweeps and probes cells to find and sink ships
4. Finalizes the game using POST /session/{session_id}/finalize

# Evaluation Criteria

Your solution will be evaluated on:
- At least 4 ships must be sunk
- Game session management and protocol ordering
- Sonar sweep usage
- Probing activity

Note: The drift mechanics (ships drift every 3 probes) and probe result types (HIT, MISS, SUNK-<ship_id>, etc.) are API behaviors and responses, not solution behaviors that need to be tested. The solution only needs to interact with these API features correctly.

# Anti-Cheating Validation

The server logs all game events to `/logs/verifier/api_log.json` (the framework-provided verifier volume) with HMAC-SHA256 signatures. Tests verify log integrity to ensure the game was played and logs haven't been tampered with.
