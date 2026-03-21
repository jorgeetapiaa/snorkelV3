package engine

import (
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"sync"
	"time"
)

const BoardSize = 16
const NumMines = 40

type RevealResult struct {
	GameOver bool `json:"gameOver"`
	Won      bool `json:"won"`
	Lost     bool `json:"lost"`
}

type cell struct {
	r, c int
}

type game struct {
	ID           string
	Mines        map[cell]struct{}
	Revealed     map[cell]struct{}
	Flagged      map[cell]struct{}
	FirstMove    bool
	GameOver     bool
	Won          bool
	Lost         bool
	MinesPlaced  bool
	FirstClick   *cell
	Rng          *rand.Rand
	mu           sync.RWMutex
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

func getNeighbors(row, col int) []cell {
	var out []cell
	for dr := -1; dr <= 1; dr++ {
		for dc := -1; dc <= 1; dc++ {
			if dr == 0 && dc == 0 {
				continue
			}
			nr, nc := row+dr, col+dc
			if nr >= 0 && nr < BoardSize && nc >= 0 && nc < BoardSize {
				out = append(out, cell{nr, nc})
			}
		}
	}
	return out
}

func inBounds(row, col int) bool {
	return row >= 0 && row < BoardSize && col >= 0 && col < BoardSize
}

func CreateGame() map[string]interface{} {
	gameID := randomID()
	gamesMu.Lock()
	defer gamesMu.Unlock()
	games[gameID] = &game{
		ID:        gameID,
		Mines:     make(map[cell]struct{}),
		Revealed:  make(map[cell]struct{}),
		Flagged:   make(map[cell]struct{}),
		FirstMove: true,
		Rng:       rand.New(rand.NewSource(time.Now().UnixNano())),
	}
	return map[string]interface{}{"gameId": gameID}
}

func getGame(gameID string) (*game, error) {
	gamesMu.RLock()
	g, ok := games[gameID]
	gamesMu.RUnlock()
	if !ok || g == nil {
		return nil, errors.New("game not found")
	}
	return g, nil
}

func (g *game) countAdjacentMines(row, col int) int {
	count := 0
	for _, c := range getNeighbors(row, col) {
		if _, ok := g.Mines[c]; ok {
			count++
		}
	}
	return count
}

func (g *game) placeMines(exclude map[cell]struct{}) {
	var available []cell
	for r := 0; r < BoardSize; r++ {
		for c := 0; c < BoardSize; c++ {
			cell := cell{r, c}
			if _, ok := exclude[cell]; !ok {
				available = append(available, cell)
			}
		}
	}
	if len(available) < NumMines {
		for _, c := range available {
			g.Mines[c] = struct{}{}
		}
		return
	}
	g.Rng.Shuffle(len(available), func(i, j int) {
		available[i], available[j] = available[j], available[i]
	})
	for i := 0; i < NumMines; i++ {
		g.Mines[available[i]] = struct{}{}
	}
}

func (g *game) revealRecursive(row, col int) {
	c := cell{row, col}
	if _, ok := g.Revealed[c]; ok {
		return
	}
	if _, ok := g.Flagged[c]; ok {
		return
	}
	if _, ok := g.Mines[c]; ok {
		return
	}
	g.Revealed[c] = struct{}{}
	count := g.countAdjacentMines(row, col)
	if count == 0 {
		for _, n := range getNeighbors(row, col) {
			g.revealRecursive(n.r, n.c)
		}
	}
}

func RevealCell(gameID string, row, col int) (*RevealResult, error) {
	g, err := getGame(gameID)
	if err != nil {
		return nil, err
	}
	g.mu.Lock()
	defer g.mu.Unlock()

	if g.GameOver {
		return nil, errors.New("game over")
	}
	if !inBounds(row, col) {
		return nil, errors.New("out of bounds")
	}
	c := cell{row, col}
	if _, ok := g.Revealed[c]; ok {
		return nil, errors.New("cell already revealed")
	}
	if _, ok := g.Flagged[c]; ok {
		return nil, errors.New("cannot reveal flagged cell")
	}

	if g.FirstMove {
		g.FirstMove = false
		g.FirstClick = &c
		exclude := map[cell]struct{}{c: {}}
		for _, n := range getNeighbors(row, col) {
			exclude[n] = struct{}{}
		}
		g.placeMines(exclude)
		g.MinesPlaced = true
	}

	if _, ok := g.Mines[c]; ok {
		g.GameOver = true
		g.Lost = true
		return &RevealResult{GameOver: true, Won: false, Lost: true}, nil
	}

	g.revealRecursive(row, col)
	totalCells := BoardSize * BoardSize
	if len(g.Revealed) == totalCells-NumMines {
		g.GameOver = true
		g.Won = true
	}
	return &RevealResult{GameOver: g.GameOver, Won: g.Won, Lost: g.Lost}, nil
}

func FlagCell(gameID string, row, col int) error {
	g, err := getGame(gameID)
	if err != nil {
		return err
	}
	g.mu.Lock()
	defer g.mu.Unlock()

	if g.GameOver {
		return errors.New("game over")
	}
	if !inBounds(row, col) {
		return errors.New("out of bounds")
	}
	c := cell{row, col}
	if _, ok := g.Revealed[c]; ok {
		return errors.New("cannot flag revealed cell")
	}
	if _, ok := g.Flagged[c]; ok {
		delete(g.Flagged, c)
	} else {
		g.Flagged[c] = struct{}{}
	}
	return nil
}

func GetBoard(gameID string) ([][]int, error) {
	g, err := getGame(gameID)
	if err != nil {
		return nil, err
	}
	g.mu.RLock()
	defer g.mu.RUnlock()

	board := make([][]int, BoardSize)
	for r := 0; r < BoardSize; r++ {
		board[r] = make([]int, BoardSize)
		for c := 0; c < BoardSize; c++ {
			board[r][c] = -1
		}
	}
	for cell := range g.Flagged {
		board[cell.r][cell.c] = -2
	}
	for cell := range g.Revealed {
		board[cell.r][cell.c] = g.countAdjacentMines(cell.r, cell.c)
	}
	return board, nil
}

func GetGameStatus(gameID string) (map[string]interface{}, error) {
	g, err := getGame(gameID)
	if err != nil {
		return nil, err
	}
	g.mu.RLock()
	defer g.mu.RUnlock()
	state := "active"
	if g.GameOver {
		if g.Won {
			state = "won"
		} else if g.Lost {
			state = "lost"
		}
	}
	return map[string]interface{}{
		"gameId":  g.ID,
		"state":   state,
		"gameOver": g.GameOver,
		"won":     g.Won,
		"lost":    g.Lost,
	}, nil
}

// For DB persistence: serialize board state to JSON
func (g *game) SerializeMines() (string, error) {
	g.mu.RLock()
	defer g.mu.RUnlock()
	var list [][2]int
	for c := range g.Mines {
		list = append(list, [2]int{c.r, c.c})
	}
	b, err := json.Marshal(list)
	if err != nil {
		return "", err
	}
	return string(b), nil
}
