package main

import (
	"fmt"
	"os"
)

func main() {
	demo := false
	for _, a := range os.Args[1:] {
		if a == "--demo" {
			demo = true
			break
		}
	}
	if demo {
		fmt.Println("Minesweeper")
		os.Exit(0)
	}
	fmt.Fprintf(os.Stderr, "Usage: game-tui --demo\n")
	os.Exit(1)
}
