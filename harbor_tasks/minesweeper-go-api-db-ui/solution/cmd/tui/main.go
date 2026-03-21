package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"math/rand"
	"net/http"
	"os"
	"time"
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

func renderBoard(boardRaw interface{}) string {
	boardArr, ok := boardRaw.([]interface{})
	if !ok {
		return "Minesweeper (invalid board)\n"
	}
	var buf bytes.Buffer
	buf.WriteString("Minesweeper\n\n")
	buf.WriteString("   ")
	for i := 0; i < 16; i++ {
		buf.WriteString(fmt.Sprintf("%d ", i%10))
	}
	buf.WriteByte('\n')
	for i, rowIf := range boardArr {
		row, _ := rowIf.([]interface{})
		buf.WriteString(fmt.Sprintf("%2d ", i))
		for _, v := range row {
			switch n := v.(type) {
			case float64:
				iv := int(n)
				if iv == -1 {
					buf.WriteByte('.')
				} else if iv == -2 {
					buf.WriteByte('F')
				} else {
					buf.WriteByte(byte('0' + iv))
				}
			default:
				buf.WriteByte('.')
			}
			buf.WriteByte(' ')
		}
		buf.WriteByte('\n')
	}
	return buf.String()
}

func runDemo() {
	gameRes, err := callAPI("/games", "POST", nil)
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	gid, _ := gameRes["gameId"].(string)
	if gid == "" {
		fmt.Fprintf(os.Stderr, "no gameId\n")
		os.Exit(1)
	}

	rng := rand.New(rand.NewSource(time.Now().UnixNano()))
	firstRow, firstCol := 8, 8
	reveal, err := callAPI("/games/"+gid+"/reveal", "POST", map[string]int{"row": firstRow, "col": firstCol})
	if err != nil {
		fmt.Fprintf(os.Stderr, "%v\n", err)
		os.Exit(1)
	}
	moves := 1
	for {
		if goVal, ok := reveal["gameOver"].(bool); ok && goVal {
			break
		}
		boardRaw, ok := reveal["board"]
		if !ok {
			break
		}
		boardArr, ok := boardRaw.([]interface{})
		if !ok {
			break
		}
		var hidden [][2]int
		for r, row := range boardArr {
			rowArr, _ := row.([]interface{})
			for c, v := range rowArr {
				if v == nil {
					continue
				}
				if f, ok := v.(float64); ok && int(f) == -1 {
					hidden = append(hidden, [2]int{r, c})
				}
			}
		}
		if len(hidden) == 0 {
			break
		}
		idx := rng.Intn(len(hidden))
		row, col := hidden[idx][0], hidden[idx][1]
		reveal, err = callAPI("/games/"+gid+"/reveal", "POST", map[string]int{"row": row, "col": col})
		if err != nil {
			fmt.Fprintf(os.Stderr, "%v\n", err)
			os.Exit(1)
		}
		moves++
	}
	board, _ := callAPI("/games/"+gid+"/board", "GET", nil)
	text := renderBoard(board["board"])
	status := reveal["won"]
	if status == true {
		text += "\nResult: Won\n"
	} else {
		text += "\nResult: Lost\n"
	}
	text += "(. = hidden, F = flagged, 0-8 = revealed count)\n"
	fmt.Print(text)

	outcome := "lost"
	if won, ok := reveal["won"].(bool); ok && won {
		outcome = "won"
	}
	result := map[string]interface{}{
		"gameId":  gid,
		"outcome": outcome,
		"moves":   moves,
	}
	resultJSON, _ := json.MarshalIndent(result, "", "  ")
	_ = os.MkdirAll("/app/output", 0755)
	_ = os.WriteFile("/app/output/demo_result.json", resultJSON, 0644)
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
