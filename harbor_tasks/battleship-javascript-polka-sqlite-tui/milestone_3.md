Milestone 3: Node TUI

A starter /app/game-tui.js exists with blessed installed via /app/package.json and modular scaffolding under /app/lib/ for grid rendering, display, API communication, argument parsing, fleet data, and a demo runner stub. Complete it to display a 10x10 grid with visual hit/miss/sink feedback via colors or symbols. Must support --demo mode: node game-tui.js --demo runs an automated game via the API, renders the board(s) to stdout, and exits 0. Uses API_BASE_URL (default http://127.0.0.1:5000). If adding npm deps, pin to exact versions.
