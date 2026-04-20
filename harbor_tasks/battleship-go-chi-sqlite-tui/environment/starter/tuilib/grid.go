package tuilib

import (
	"fmt"
	"strings"
)

type Shot struct {
	Row    int
	Col    int
	Result string
}

func CreateEmptyGrid() [][]string {
	grid := make([][]string, BoardSize)
	for i := range grid {
		row := make([]string, BoardSize)
		for j := range row {
			row[j] = WaterSymbol
		}
		grid[i] = row
	}
	return grid
}

func FormatGrid(title string, grid [][]string) string {
	headerCols := make([]string, BoardSize)
	for i := 0; i < BoardSize; i++ {
		headerCols[i] = fmt.Sprintf("%d", i)
	}
	header := "   " + strings.Join(headerCols, " ")
	rows := make([]string, len(grid))
	for i, row := range grid {
		rows[i] = fmt.Sprintf("%d  %s", i, strings.Join(row, " "))
	}
	out := []string{title, "", header}
	out = append(out, rows...)
	return strings.Join(out, "\n")
}

func UpdateGridWithShots(grid [][]string, shots []Shot) {
	for _, shot := range shots {
		if shot.Row < 0 || shot.Row >= BoardSize {
			continue
		}
		if shot.Col < 0 || shot.Col >= BoardSize {
			continue
		}
		grid[shot.Row][shot.Col] = SymbolForResult(shot.Result)
	}
}
