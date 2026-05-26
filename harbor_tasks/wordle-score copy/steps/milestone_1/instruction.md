Write solver files in /app for the Node.js 24 ESM Wordle strategy simulator under /app/src. A seeded tournament is initialized before the solver is invoked with: node /app/solver.mjs <base_url>. Leave /app/src and /app/package.json unchanged. You can use GET /state to inspect the answer list and allowed guesses, then submit ONE strategy via POST /plan. The server scores the hidden rounds immediately, and later /plan calls return 409.

Public state includes level, seed, word_length, max_guesses, rounds, score, status, end_reason, plan_submitted, answers, allowed_guesses, scoring, tournament, and server_info. The strategy payload is:

```json
{
  "strategy": {
    "opening_guesses": ["crane"],
    "weights": {
      "expected_remaining": 100,
      "largest_bucket": 4,
      "candidate_bonus": 18,
      "new_letter_bonus": 4,
      "unique_letter_bonus": 1
    },
    "hard_mode": true
  }
}
```

Opening guesses must be in allowed_guesses. Passing runs end with status complete and end_reason submitted_strategy.

For this milestone, implement /app/solver.mjs for level 1. It uses four-letter words, five guesses per round, and needs a score of at least 3500.
