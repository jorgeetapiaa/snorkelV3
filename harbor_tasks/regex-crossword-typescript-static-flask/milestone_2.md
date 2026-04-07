Milestone 2 -- API Integration

Connect to the clues API. GET http://127.0.0.1:5000/api/board returns:

```json
{
  "row_patterns": ["...", "..."],
  "col_patterns": ["...", "..."],
  "rows": 6,
  "cols": 7
}
```

Fetch patterns when the page loads. Display row and column regex clues in the UI (e.g. margins or tooltips).
