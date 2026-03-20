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

type shotInfo struct {
	Row    int    `json:"row"`
	Col    int    `json:"col"`
	Result string `json:"result"`
}

func renderBoard(shots []shotInfo) string {
	grid := make([][]byte, 10)
	for i := range grid {
		grid[i] = make([]byte, 10)
		for j := range grid[i] {
			grid[i][j] = '.'
		}
	}
	for _, s := range shots {
		if s.Row >= 0 && s.Row < 10 && s.Col >= 0 && s.Col < 10 {
			if s.Result == "hit" || s.Result == "sink" {
				grid[s.Row][s.Col] = 'X'
			} else {
				grid[s.Row][s.Col] = 'O'
			}
		}
	}
	var buf bytes.Buffer
	buf.WriteString("Battleship - Target Board\n\n")
	buf.WriteString("   ")
	for i := 0; i < 10; i++ {
		buf.WriteByte(byte('0' + i))
		buf.WriteByte(' ')
	}
	buf.WriteByte('\n')
	for i, row := range grid {
		buf.WriteString(fmt.Sprintf("%d  ", i))
		for _, c := range row {
			buf.WriteByte(c)
			buf.WriteByte(' ')
		}
		buf.WriteByte('\n')
	}
	return buf.String()
}

func runDemo() {
	p1, err := callAPI("/register", "POST", map[string]string{"name": "TUI_1"})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	p2, err := callAPI("/register", "POST", map[string]string{"name": "TUI_2"})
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
	var p1Shots []shotInfo
	var winner interface{}
	for idx := range p2ShipCells {
		row, col := p2ShipCells[idx][0], p2ShipCells[idx][1]
		shot, err := callAPI("/games/"+gid+"/shots", "POST", map[string]interface{}{"playerId": pid1, "row": row, "col": col})
		if err != nil {
			fmt.Fprintf(os.Stderr, "%v\n", err)
			os.Exit(1)
		}
		p1Shots = append(p1Shots, shotInfo{Row: row, Col: col, Result: shot["result"].(string)})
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
	boardText := renderBoard(p1Shots)
	winnerStr := "N/A"
	if winner != nil {
		winnerStr = fmt.Sprint(winner)
	}
	footer := fmt.Sprintf("\nWinner: %s\n(. = water, O = miss, X = hit/sink)", winnerStr)
	fmt.Print(boardText + footer + "\n")
}

func main() {
	demo := false
	for _, a := range os.Args[1:] {
		if a == "--demo" {
			demo = true
			break
		}
	}
	if demo {
		runDemo()
		os.Exit(0)
	}
	fmt.Fprintf(os.Stderr, "Usage: game-tui --demo\n")
	os.Exit(1)
}
