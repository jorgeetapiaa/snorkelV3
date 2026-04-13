Milestone 2: API Integration
Connect to the clues API. GET http://127.0.0.1:5000/api/board returns:

```json
{
  "row_patterns": ["...", "..."],
  "col_patterns": ["...", "..."],
  "rows": 6,
  "cols": 7
}
```

The browser page must load this board JSON from the same origin as the UI—for example, implement GET /api/board on the Node server and forward that request to http://127.0.0.1:5000/api/board. Calling port 5000 directly from page scripts is unreliable because it is a different origin than the UI.

Fetch patterns when the page loads. Display row and column regex clues in the UI (e.g. margins or tooltips).
