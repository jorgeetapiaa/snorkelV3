#!/usr/bin/env bash
# Milestone 3: Go TUI binary at /app/game-tui.

set -euo pipefail
mkdir -p /app/cmd/tui /app/tuilib

cat > /app/tuilib/demo_runner.go << 'DEMO'
package tuilib

import "fmt"

func RunDemo() error {
	p1, err := Call(PathRegister, "POST", map[string]any{"name": "TUI_1"})
	if err != nil {
		return err
	}
	p2, err := Call(PathRegister, "POST", map[string]any{"name": "TUI_2"})
	if err != nil {
		return err
	}
	p1ID, _ := p1["playerId"].(string)
	p2ID, _ := p2["playerId"].(string)

	game, err := Call(PathGames, "POST", map[string]any{"playerId": p1ID})
	if err != nil {
		return err
	}
	gameID, _ := game["gameId"].(string)

	if _, err := Call(PathGameJoin(gameID), "POST", map[string]any{"playerId": p2ID}); err != nil {
		return err
	}
	if _, err := Call(PathGamePlace(gameID), "POST", map[string]any{"playerId": p1ID, "ships": FleetP1}); err != nil {
		return err
	}
	if _, err := Call(PathGamePlace(gameID), "POST", map[string]any{"playerId": p2ID, "ships": FleetP2}); err != nil {
		return err
	}

	p2ShipCells := [][2]int{
		{0, 6}, {1, 6}, {2, 6}, {3, 6}, {4, 6},
		{1, 8}, {2, 8}, {3, 8}, {4, 8},
		{6, 6}, {7, 6}, {8, 6},
		{6, 8}, {7, 8}, {8, 8},
		{8, 1}, {8, 2},
	}
	p2MissCells := [][2]int{
		{9, 9}, {9, 8}, {9, 7}, {9, 6}, {9, 5}, {9, 4}, {9, 3}, {9, 2}, {9, 1},
		{7, 9}, {6, 9}, {5, 9}, {4, 9}, {3, 9}, {2, 9}, {1, 9}, {0, 9},
	}

	var p1Shots []Shot
	var winner any
	gameOver := false

	for idx, cell := range p2ShipCells {
		shot, err := Call(PathGameShots(gameID), "POST", map[string]any{
			"playerId": p1ID, "row": cell[0], "col": cell[1],
		})
		if err != nil {
			return err
		}
		result, _ := shot["result"].(string)
		p1Shots = append(p1Shots, Shot{Row: cell[0], Col: cell[1], Result: result})
		if go_, ok := shot["gameOver"].(bool); ok {
			gameOver = go_
		}
		winner = shot["winner"]
		if gameOver {
			break
		}
		mc := p2MissCells[idx%len(p2MissCells)]
		p2Shot, err := Call(PathGameShots(gameID), "POST", map[string]any{
			"playerId": p2ID, "row": mc[0], "col": mc[1],
		})
		if err != nil {
			return err
		}
		if go_, ok := p2Shot["gameOver"].(bool); ok {
			gameOver = go_
		}
		winner = p2Shot["winner"]
		if gameOver {
			break
		}
	}

	grid := CreateEmptyGrid()
	UpdateGridWithShots(grid, p1Shots)
	board := FormatGrid("Battleship - Target Board", grid)
	winnerStr := "N/A"
	if w, ok := winner.(string); ok && w != "" {
		winnerStr = w
	}
	footer := fmt.Sprintf("\nWinner: %s\n(. = water, O = miss, X = hit/sink)", winnerStr)
	DisplayBoard(board + footer)
	return nil
}
DEMO

cat > /app/cmd/tui/main.go << 'TUI'
package main

import (
	"fmt"
	"os"

	"app/tuilib"
)

func main() {
	args := tuilib.ParseArgs(os.Args[1:])
	if _, ok := args["demo"]; ok || hasFlag(os.Args[1:], "--demo") {
		if err := tuilib.RunDemo(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	fmt.Fprintln(os.Stderr, "Usage: game-tui --demo")
	os.Exit(1)
}

func hasFlag(args []string, flag string) bool {
	for _, a := range args {
		if a == flag {
			return true
		}
	}
	return false
}
TUI

cd /app
CGO_ENABLED=1 go build -o /app/game-tui ./cmd/tui
