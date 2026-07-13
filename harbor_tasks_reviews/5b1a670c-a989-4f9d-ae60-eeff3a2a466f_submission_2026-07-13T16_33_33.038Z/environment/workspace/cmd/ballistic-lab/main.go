package main

import (
	"fmt"
	"os"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: ballistic-lab <subcommand>")
		os.Exit(1)
	}
	cmd := os.Args[1]
	switch cmd {
	case "extract-decisions":
		fmt.Fprintln(os.Stderr, "extract-decisions is not implemented yet")
	case "analyze-profiles":
		fmt.Fprintln(os.Stderr, "analyze-profiles is not implemented yet")
	case "validate-trends":
		fmt.Fprintln(os.Stderr, "validate-trends is not implemented yet")
	default:
		fmt.Fprintf(os.Stderr, "unknown subcommand %s\n", cmd)
		os.Exit(1)
	}
	os.Exit(1)
}
