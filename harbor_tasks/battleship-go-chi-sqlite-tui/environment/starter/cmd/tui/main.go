// Battleship TUI client.
//
// --demo plays an automated game via the API, renders a 10x10 board to stdout,
// and exits 0. Helpers live in /app/tuilib.
package main

import (
	"fmt"
	"os"

	"app/tuilib"
)

func main() {
	args := tuilib.ParseArgs(os.Args[1:])
	if _, ok := args["demo"]; ok || hasFlag(os.Args[1:], "--demo") {
		// TODO: call your runDemo function here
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
