// Package tuilib re-exports core helpers used by /app/cmd/tui (and available
// to /app/cmd/cli) for board rendering, the API client, demo orchestration,
// and config defaults.
//
// See:
//   - constants.go: BoardSize and symbol constants
//   - symbols.go:   SymbolForResult mapping
//   - grid.go:      board grid helpers
//   - env.go:       GetAPIBaseURL
//   - api_client.go: minimal JSON HTTP client
//   - api_paths.go: route path helpers
//   - args.go:      simple long-flag parser
//   - fleet_data.go: scripted demo fleets
//   - display.go:   tview/isatty board renderer
//   - demo_runner.go: end-to-end TUI demo
package tuilib
