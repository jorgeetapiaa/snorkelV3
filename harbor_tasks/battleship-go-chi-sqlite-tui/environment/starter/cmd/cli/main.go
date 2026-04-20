// Battleship CLI client.
//
// Implement the seven commands described in /app/cli-reference.md against the
// chi server. See /app/tuilib for reusable helpers (HTTP client, args, env,
// fleet data).
package main

import (
	"fmt"
	"os"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "Usage: game-cli <register|create-game|join-game|place|fire|status|run-demo> [options]")
		os.Exit(1)
	}
	fmt.Fprintf(os.Stderr, "TODO: implement command %q\n", os.Args[1])
	os.Exit(1)
}
