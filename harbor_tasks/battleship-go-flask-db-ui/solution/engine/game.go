package engine

import (
	"errors"
	"fmt"
	"math/rand"
	"sync"
	"time"
)

const Size = 10

var Fleet = []int{5, 4, 3, 3, 2}

type Placement struct {
	Row         int    `json:"row"`
	Col         int    `json:"col"`
	Length      int    `json:"length"`
	Orientation string `json:"orientation"`
}

type ShotResult struct {
	Result   string  `json:"result"`
	GameOver bool    `json:"game_over"`
	Winner   *string `json:"winner"`
}

type cell struct {
	r, c int
}

type game struct {
	ID          string
	Boards      map[string][][]int
	Ships       map[string][][]cell
	Sides       []string
	CurrentTurn string
	Shots       []shotRec
	GameOver    bool
	Winner      *string
	mu          sync.RWMutex
}

type shotRec struct {
	Shooter string
	Row     int
	Col     int
	Result  string
}

var games = make(map[string]*game)
var gamesMu sync.RWMutex

func init() {
	rand.Seed(time.Now().UnixNano())
}

func randomID() string {
	const chars = "abcdefghijklmnopqrstuvwxyz0123456789"
	b := make([]byte, 9)
	for i := range b {
		b[i] = chars[rand.Intn(len(chars))]
	}
	return fmt.Sprintf("g_%d_%s", time.Now().UnixNano(), string(b))
}

func CreateGame() map[string]interface{} {
	gameID := randomID()
	gamesMu.Lock()
	defer gamesMu.Unlock()
	games[gameID] = &game{
		ID:          gameID,
		Boards:      make(map[string][][]int),
		Ships:       make(map[string][][]cell),
		Sides:       nil,
		CurrentTurn: "",
		Shots:       nil,
		GameOver:    false,
		Winner:      nil,
	}
	return map[string]interface{}{"id": gameID}
}

func getGame(gameID string) (*game, error) {
	gamesMu.RLock()
	g, ok := games[gameID]
	gamesMu.RUnlock()
	if !ok || g == nil {
		return nil, errors.New("Game not found")
	}
	return g, nil
}

func cells(row, col, length int, orientation string) []cell {
	flat := make([]cell, length)
	for i := 0; i < length; i++ {
		if orientation == "horizontal" {
			flat[i] = cell{row, col + i}
		} else {
			flat[i] = cell{row + i, col}
		}
	}
	return flat
}

func inBounds(row, col int) bool {
	return row >= 0 && row < Size && col >= 0 && col < Size
}

func PlaceShips(gameID, playerID string, placements []Placement) error {
	g, err := getGame(gameID)
	if err != nil {
		return err
	}
	g.mu.Lock()
	defer g.mu.Unlock()

	if len(placements) != len(Fleet) {
		return errors.New("Invalid fleet")
	}
	for i := range Fleet {
		if placements[i].Length != Fleet[i] {
			return errors.New("Invalid fleet lengths")
		}
	}

	board := make([][]int, Size)
	for i := range board {
		board[i] = make([]int, Size)
	}
	ships := make([][]cell, 0, len(placements))

	for idx, p := range placements {
		orient := p.Orientation
		if orient == "" {
			orient = "horizontal"
		}
		if orient != "horizontal" && orient != "vertical" {
			return errors.New("Invalid orientation")
		}
		flat := make([]cell, p.Length)
		for i := 0; i < p.Length; i++ {
			var r, c int
			if orient == "horizontal" {
				r, c = p.Row, p.Col+i
			} else {
				r, c = p.Row+i, p.Col
			}
			if !inBounds(r, c) {
				return errors.New("Out of bounds")
			}
			if board[r][c] != 0 {
				return errors.New("Overlap")
			}
			board[r][c] = idx + 1
			flat[i] = cell{r, c}
		}
		ships = append(ships, flat)
	}

	for _, shipCells := range ships {
		for _, c := range shipCells {
			for dr := -1; dr <= 1; dr++ {
				for dc := -1; dc <= 1; dc++ {
					if dr == 0 && dc == 0 {
						continue
					}
					nr, nc := c.r+dr, c.c+dc
					if !inBounds(nr, nc) {
						continue
					}
					if board[nr][nc] == 0 {
						continue
					}
					inThisShip := false
					for _, sc := range shipCells {
						if sc.r == nr && sc.c == nc {
							inThisShip = true
							break
						}
					}
					if !inThisShip {
						return errors.New("Ships cannot touch")
					}
				}
			}
		}
	}

	found := false
	for _, s := range g.Sides {
		if s == playerID {
			found = true
			break
		}
	}
	if !found {
		if len(g.Sides) >= 2 {
			return errors.New("Game full")
		}
		g.Sides = append(g.Sides, playerID)
		if len(g.Sides) == 2 {
			g.CurrentTurn = g.Sides[0]
		}
	}
	g.Boards[playerID] = board
	g.Ships[playerID] = ships
	return nil
}

func FireShot(gameID string, row, col int) (*ShotResult, error) {
	g, err := getGame(gameID)
	if err != nil {
		return nil, err
	}
	g.mu.Lock()
	defer g.mu.Unlock()

	if g.GameOver {
		return nil, errors.New("Game already finished")
	}
	if !inBounds(row, col) {
		return nil, errors.New("Out of bounds")
	}
	shooter := g.CurrentTurn
	if shooter == "" || len(g.Sides) != 2 {
		return nil, errors.New("Both players must place ships before shooting")
	}
	target := g.Sides[1]
	if g.Sides[0] == shooter {
		target = g.Sides[1]
	} else {
		target = g.Sides[0]
	}
	targetBoard := g.Boards[target]
	if targetBoard == nil {
		return nil, errors.New("Both players must place ships before shooting")
	}
	if targetBoard[row][col] < 0 {
		return nil, errors.New("Cell already shot")
	}

	result := "miss"
	value := targetBoard[row][col]
	if value > 0 {
		targetBoard[row][col] = -value
		ship := g.Ships[target][value-1]
		sunk := true
		for _, c := range ship {
			if targetBoard[c.r][c.c] >= 0 {
				sunk = false
				break
			}
		}
		if sunk {
			result = "sink"
		} else {
			result = "hit"
		}
		noShipsLeft := true
		for _, s := range g.Ships[target] {
			for _, c := range s {
				if targetBoard[c.r][c.c] >= 0 {
					noShipsLeft = false
					break
				}
			}
		}
		if noShipsLeft {
			g.GameOver = true
			g.Winner = &shooter
		}
	} else {
		targetBoard[row][col] = -999
	}

	g.Shots = append(g.Shots, shotRec{shooter, row, col, result})
	g.CurrentTurn = target

	var winner *string
	if g.GameOver && g.Winner != nil {
		winner = g.Winner
	}
	return &ShotResult{Result: result, GameOver: g.GameOver, Winner: winner}, nil
}

func GetGame(gameID string) (map[string]interface{}, error) {
	g, err := getGame(gameID)
	if err != nil {
		return nil, err
	}
	g.mu.RLock()
	defer g.mu.RUnlock()
	ct := ""
	if g.CurrentTurn != "" {
		ct = g.CurrentTurn
	}
	return map[string]interface{}{
		"id":           g.ID,
		"current_turn": ct,
		"sides":        g.Sides,
	}, nil
}
