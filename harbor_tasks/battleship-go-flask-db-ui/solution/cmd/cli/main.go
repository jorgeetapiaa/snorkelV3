package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
)

var apiBaseURL = "http://127.0.0.1:5000"

func init() {
	if u := os.Getenv("API_BASE_URL"); u != "" {
		apiBaseURL = u
	}
}

func ensureOutputDir() {
	_ = os.MkdirAll("/app/output", 0755)
}

func callAPI(path, method string, body interface{}) (map[string]interface{}, error) {
	var reqBody io.Reader
	if body != nil {
		b, err := json.Marshal(body)
		if err != nil {
			return nil, err
		}
		reqBody = bytes.NewReader(b)
	}
	req, err := http.NewRequest(method, apiBaseURL+path, reqBody)
	if err != nil {
		return nil, err
	}
	if body != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	data, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, err
	}
	var out map[string]interface{}
	if len(data) > 0 {
		if err := json.Unmarshal(data, &out); err != nil {
			out = map[string]interface{}{"raw": string(data)}
		}
	}
	if resp.StatusCode >= 400 {
		fmt.Fprintf(os.Stderr, "%s\n", string(data))
		os.Exit(1)
	}
	return out, nil
}

func parseArgs(args []string) map[string]string {
	m := make(map[string]string)
	for i := 0; i < len(args); i++ {
		if len(args[i]) > 2 && args[i][:2] == "--" {
			key := args[i][2:]
			if i+1 < len(args) {
				m[key] = args[i+1]
				i++
			}
		}
	}
	return m
}

func main() {
	args := parseArgs(os.Args[2:])
	cmd := ""
	if len(os.Args) > 1 {
		cmd = os.Args[1]
	}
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
		fmt.Fprintf(os.Stderr, "Usage: game-cli <register|create-game|join-game|place|fire|status|run-demo> [options]\n")
		os.Exit(1)
	}
}

func cmdRegister(args map[string]string) {
	name := args["name"]
	if name == "" {
		name = "Player"
	}
	player, err := callAPI("/register", "POST", map[string]string{"name": name})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	ensureOutputDir()
	pid, _ := player["playerId"].(string)
	payload := map[string]string{"playerId": pid}
	b, _ := json.MarshalIndent(payload, "", "  ")
	_ = os.WriteFile("/app/output/session.json", b, 0644)
	out, _ := json.MarshalIndent(payload, "", "  ")
	fmt.Println(string(out))
}

func cmdCreateGame(args map[string]string) {
	playerID := args["playerId"]
	if playerID == "" {
		fmt.Fprintf(os.Stderr, "Missing --playerId\n")
		os.Exit(1)
	}
	game, err := callAPI("/games", "POST", map[string]string{"playerId": playerID})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	ensureOutputDir()
	session := make(map[string]string)
	if data, err := os.ReadFile("/app/output/session.json"); err == nil {
		_ = json.Unmarshal(data, &session)
	}
	if gid, ok := game["gameId"].(string); ok {
		session["gameId"] = gid
	}
	session["playerId"] = playerID
	b, _ := json.MarshalIndent(session, "", "  ")
	_ = os.WriteFile("/app/output/session.json", b, 0644)
	out, _ := json.MarshalIndent(game, "", "  ")
	fmt.Println(string(out))
}

func cmdJoinGame(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	if gameID == "" || playerID == "" {
		fmt.Fprintf(os.Stderr, "Missing --gameId or --playerId\n")
		os.Exit(1)
	}
	data, err := callAPI("/games/"+gameID+"/join", "POST", map[string]string{"playerId": playerID})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	out, _ := json.MarshalIndent(data, "", "  ")
	fmt.Println(string(out))
}

func cmdPlace(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	shipsJSON := args["ships"]
	if gameID == "" || playerID == "" || shipsJSON == "" {
		fmt.Fprintf(os.Stderr, "Missing --gameId, --playerId, or --ships\n")
		os.Exit(1)
	}
	var ships []map[string]interface{}
	if err := json.Unmarshal([]byte(shipsJSON), &ships); err != nil {
		fmt.Fprintf(os.Stderr, "Invalid ships JSON: %v\n", err)
		os.Exit(1)
	}
	data, err := callAPI("/games/"+gameID+"/place", "POST", map[string]interface{}{"playerId": playerID, "ships": ships})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	out, _ := json.MarshalIndent(data, "", "  ")
	fmt.Println(string(out))
}

func cmdFire(args map[string]string) {
	gameID := args["gameId"]
	playerID := args["playerId"]
	row, col := args["row"], args["col"]
	if gameID == "" || playerID == "" || row == "" || col == "" {
		fmt.Fprintf(os.Stderr, "Missing --gameId, --playerId, --row, or --col\n")
		os.Exit(1)
	}
	var r, c int
	fmt.Sscanf(row, "%d", &r)
	fmt.Sscanf(col, "%d", &c)
	body := map[string]interface{}{"playerId": playerID, "row": r, "col": c}
	data, err := callAPI("/games/"+gameID+"/shots", "POST", body)
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	out, _ := json.MarshalIndent(data, "", "  ")
	fmt.Println(string(out))
}

func cmdStatus(args map[string]string) {
	gameID := args["gameId"]
	if gameID == "" {
		fmt.Fprintf(os.Stderr, "Missing --gameId\n")
		os.Exit(1)
	}
	data, err := callAPI("/games/"+gameID, "GET", nil)
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	out, _ := json.MarshalIndent(data, "", "  ")
	fmt.Println(string(out))
}

var fleetP1 = []map[string]interface{}{
	{"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
	{"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
	{"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
	{"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
	{"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
}
var fleetP2 = []map[string]interface{}{
	{"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
	{"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
	{"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
	{"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
	{"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
}

var p2ShipCells = [][2]int{
	{0, 6}, {1, 6}, {2, 6}, {3, 6}, {4, 6},
	{1, 8}, {2, 8}, {3, 8}, {4, 8},
	{6, 6}, {7, 6}, {8, 6},
	{6, 8}, {7, 8}, {8, 8},
	{8, 1}, {8, 2},
}
var p2MissCells = [][2]int{
	{9, 9}, {9, 8}, {9, 7}, {9, 6}, {9, 5}, {9, 4}, {9, 3}, {9, 2}, {9, 1},
	{7, 9}, {6, 9}, {5, 9}, {4, 9}, {3, 9}, {2, 9}, {1, 9}, {0, 9},
}

func cmdRunDemo(args map[string]string) {
	name := args["name"]
	if name == "" {
		name = "DemoRunner"
	}
	p1, err := callAPI("/register", "POST", map[string]string{"name": name + "_1"})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	p2, err := callAPI("/register", "POST", map[string]string{"name": name + "_2"})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	pid1, _ := p1["playerId"].(string)
	pid2, _ := p2["playerId"].(string)
	game1, err := callAPI("/games", "POST", map[string]string{"playerId": pid1})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	gid, _ := game1["gameId"].(string)
	_, err = callAPI("/games/"+gid+"/join", "POST", map[string]string{"playerId": pid2})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	_, err = callAPI("/games/"+gid+"/place", "POST", map[string]interface{}{"playerId": pid1, "ships": fleetP1})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	_, err = callAPI("/games/"+gid+"/place", "POST", map[string]interface{}{"playerId": pid2, "ships": fleetP2})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	var winner interface{}
	var shots []interface{}
	for idx := range p2ShipCells {
		row, col := p2ShipCells[idx][0], p2ShipCells[idx][1]
		shot, err := callAPI("/games/"+gid+"/shots", "POST", map[string]interface{}{"playerId": pid1, "row": row, "col": col})
		if err != nil {
			fmt.Fprintf(os.Stderr, "%v\n", err)
			os.Exit(1)
		}
		winner = shot["winner"]
		if goVal, ok := shot["gameOver"].(bool); ok && goVal {
			break
		}
		mr, mc := p2MissCells[idx%len(p2MissCells)][0], p2MissCells[idx%len(p2MissCells)][1]
		p2Shot, err := callAPI("/games/"+gid+"/shots", "POST", map[string]interface{}{"playerId": pid2, "row": mr, "col": mc})
		if err != nil {
			fmt.Fprintf(os.Stderr, "%v\n", err)
			os.Exit(1)
		}
		winner = p2Shot["winner"]
		if goVal, ok := p2Shot["gameOver"].(bool); ok && goVal {
			break
		}
	}
	hist, err := callAPI("/games/"+gid+"/history", "GET", nil)
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	if h, ok := hist["history"].([]interface{}); ok {
		shots = h
	}
	summary := map[string]interface{}{"gameId": gid, "winner": winner, "shots": shots}
	ensureOutputDir()
	b, _ := json.MarshalIndent(summary, "", "  ")
	_ = os.WriteFile("/app/output/game_summary.json", b, 0644)
	out, _ := json.MarshalIndent(summary, "", "  ")
	fmt.Println(string(out))
}
