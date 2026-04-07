Milestone 4: Automated demo player. Implement /app/demo (compiled C++ binary) to create a game via API, make random or simple heuristic reveal/flag moves until win or loss, and write /app/output/demo_result.json when complete. The demo must exit with code 0 on success. The JSON must include:
```json
{
  "gameId": "string",
  "outcome": "won or lost",
  "moves": 1
}
```
Ensure /app/output exists before writing.
