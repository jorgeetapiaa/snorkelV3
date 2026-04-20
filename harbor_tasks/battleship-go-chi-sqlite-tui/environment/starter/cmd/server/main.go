// Battleship chi HTTP server.
//
// Wire up github.com/go-chi/chi/v5 with all routes documented in
// /app/api-reference.md, persisting to /app/data/games.db via
// github.com/mattn/go-sqlite3, and binding to 0.0.0.0 on PORT (default 5000).
package main

import (
	"fmt"
	"os"
)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "5000"
	}
	fmt.Fprintf(os.Stderr, "TODO: implement chi server on 0.0.0.0:%s\n", port)
	os.Exit(1)
}
