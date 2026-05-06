Milestone 4: Implement an automated demo player at /app/demo.js that uses API_BASE_URL when set, otherwise http://127.0.0.1:5000, creates a game via the API, plays moves until win or loss, and writes /app/output/demo_result.json with this schema:

```json
{
  "gameId": "string",
  "outcome": "won",
  "moves": 1
}
```

outcome is either won or lost; moves is a positive integer.