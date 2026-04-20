#!/usr/bin/env bash
# Milestone 2: Go CLI binary at /app/game-cli.

set -euo pipefail
mkdir -p /app/cmd/cli /app/output

cat > /app/cmd/cli/main.go << 'CLI'
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	"app/tuilib"
)

func ensureOutputDir() {
	_ = os.MkdirAll("/app/output", 0o755)
}

func writeJSON(path string, v any) error {
	ensureOutputDir()
	raw, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(path, raw, 0o644)
}

func readSession() map[string]any {
	out := map[string]any{}
	data, err := os.ReadFile("/app/output/session.json")
	if err != nil {
		return out
	}
	_ = json.Unmarshal(data, &out)
	return out
}

func writeSession(s map[string]any) {
	_ = writeJSON("/app/output/session.json", s)
}

func print(v any) {
	raw, _ := json.Marshal(v)
	fmt.Println(string(raw))
}

func die(msg string) {
	fmt.Fprintln(os.Stderr, msg)
	os.Exit(1)
}

func mustCall(path, method string, body any) map[string]any {
	data, err := tuilib.Call(path, method, body)
	if err != nil {
		raw, _ := json.Marshal(data)
		fmt.Fprintln(os.Stderr, string(raw))
		os.Exit(1)
	}
	return data
}

func cmdRegister(args map[string]string) {
	name := args["name"]
	if name == "" {
		name = "Player"
	}
	resp := mustCall(tuilib.PathRegister, "POST", map[string]any{"name": name})
	playerID, _ := resp["playerId"].(string)
	payload := map[string]any{"playerId": playerID}
	writeSession(payload)
	print(payload)
}

func cmdCreateGame(args map[string]string) {
	playerID := args["playerId"]
	if playerID == "" {
		die("Missing --playerId")
	}
	resp := mustCall(tuilib.PathGames, "POST", map[string]any{"playerId": playerID})
	session := readSession()
	session["gameId"] = resp["gameId"]
	session["playerId"] = playerID
	writeSession(session)
	print(resp)
}

func cmdJoinGame(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	if gameID == "" || playerID == "" {
		die("Missing --gameId or --playerId")
	}
	resp := mustCall(tuilib.PathGameJoin(gameID), "POST", map[string]any{"playerId": playerID})
	print(resp)
}

func cmdPlace(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	shipsJSON := args["ships"]
	if gameID == "" || playerID == "" || shipsJSON == "" {
		die("Missing --gameId, --playerId, or --ships")
	}
	var ships []map[string]any
	if err := json.Unmarshal([]byte(shipsJSON), &ships); err != nil {
		die("Invalid ships JSON: " + err.Error())
	}
	resp := mustCall(tuilib.PathGamePlace(gameID), "POST", map[string]any{"playerId": playerID, "ships": ships})
	print(resp)
}

func cmdFire(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	row, errR := strconv.Atoi(args["row"])
	col, errC := strconv.Atoi(args["col"])
	if gameID == "" || playerID == "" || errR != nil || errC != nil {
		die("Missing --gameId, --playerId, --row, or --col")
	}
	resp := mustCall(tuilib.PathGameShots(gameID), "POST", map[string]any{
		"playerId": playerID, "row": row, "col": col,
	})
	print(resp)
}

func cmdStatus(args map[string]string) {
	gameID := args["gameId"]
	if gameID == "" {
		die("Missing --gameId")
	}
	resp := mustCall(tuilib.PathGame(gameID), "GET", nil)
	print(resp)
}

func cmdRunDemo(args map[string]string) {
	name := args["name"]
	if name == "" {
		name = "DemoRunner"
	}
	p1 := mustCall(tuilib.PathRegister, "POST", map[string]any{"name": name + "_1"})
	p2 := mustCall(tuilib.PathRegister, "POST", map[string]any{"name": name + "_2"})
	p1ID, _ := p1["playerId"].(string)
	p2ID, _ := p2["playerId"].(string)
	game := mustCall(tuilib.PathGames, "POST", map[string]any{"playerId": p1ID})
	gameID, _ := game["gameId"].(string)
	mustCall(tuilib.PathGameJoin(gameID), "POST", map[string]any{"playerId": p2ID})
	mustCall(tuilib.PathGamePlace(gameID), "POST", map[string]any{"playerId": p1ID, "ships": tuilib.FleetP1})
	mustCall(tuilib.PathGamePlace(gameID), "POST", map[string]any{"playerId": p2ID, "ships": tuilib.FleetP2})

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

	var winner any
	gameOver := false
	for idx, cell := range p2ShipCells {
		shot := mustCall(tuilib.PathGameShots(gameID), "POST", map[string]any{
			"playerId": p1ID, "row": cell[0], "col": cell[1],
		})
		if g, ok := shot["gameOver"].(bool); ok {
			gameOver = g
		}
		winner = shot["winner"]
		if gameOver {
			break
		}
		mc := p2MissCells[idx%len(p2MissCells)]
		p2Shot := mustCall(tuilib.PathGameShots(gameID), "POST", map[string]any{
			"playerId": p2ID, "row": mc[0], "col": mc[1],
		})
		if g, ok := p2Shot["gameOver"].(bool); ok {
			gameOver = g
		}
		winner = p2Shot["winner"]
		if gameOver {
			break
		}
	}

	hist := mustCall(tuilib.PathGameHistory(gameID), "GET", nil)
	shots, _ := hist["history"].([]any)
	if shots == nil {
		shots = []any{}
	}
	summary := map[string]any{
		"gameId": gameID,
		"winner": winner,
		"shots":  shots,
	}
	_ = writeJSON("/app/output/game_summary.json", summary)
	print(summary)
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "Usage: game-cli <register|create-game|join-game|place|fire|status|run-demo> [options]")
		os.Exit(1)
	}
	cmd := os.Args[1]
	args := tuilib.ParseArgs(os.Args[2:])
	switch cmd {
	case "register":
		cmdRegister(args)
	case "create-game":
		cmdCreateGame(args)
	case "join-game":
		cmdJoinGame(args)
	case "place":
		cmdPlace(args)
	case "fire":
		cmdFire(args)
	case "status":
		cmdStatus(args)
	case "run-demo":
		cmdRunDemo(args)
	default:
		fmt.Fprintln(os.Stderr, "Unknown command:", cmd)
		os.Exit(1)
	}
}
CLI

cd /app
CGO_ENABLED=1 go build -o /app/game-cli ./cmd/cli
