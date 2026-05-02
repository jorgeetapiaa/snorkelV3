Milestone 4: Automated demo player at /app/demo.js. Create a game via the API, play moves until win or loss, and write /app/output/demo_result.json with the schema:

```json
{
  "gameId": "string",
  "outcome": "won",
  "moves": 1
}
```

outcome is either won or lost; moves is a positive integer.
