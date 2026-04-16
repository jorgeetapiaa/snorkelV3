Build under `/app`: Express + SQLite, CSV export, and a small Python script that emits Superset-style JSON (no live Superset).

Ship so this passes static checks: `/app/package.json` pins versions (no `^` or `~`), lists `express` and `better-sqlite3` or `sqlite3`, defines `start` without a `PORT=` prefix in the script line—use 3000 in code when `PORT` is unset. Server lives in `.js` or `.ts` under `/app`, imports `express`, and includes the literal `/app/data/logs.db`. Day-to-day: `cd /app`, `npm install`, `npm start`.


1. API + SQLite

Database lives at `/app/data/logs.db` inside `/app/data`. Table `logs`: columns `id`, `timestamp`, `level`, `source`, `message`; `id` is INTEGER or INT primary key; the other four are TEXT.

Endpoints: `GET /api/health` returns 200, response `Content-Type` includes `application/json`, body includes `"status": "ok"`. `POST /api/logs` accepts a JSON object or array of objects; each log needs `timestamp`, `level`, `source`, `message`; bad JSON or missing fields → 4xx; on success 201 with `Content-Type` including `application/json`, single-object bodies include `"ok": true`, array bodies include `"count"` equal to the array length. `GET /api/logs` returns a JSON array, `Content-Type` includes `application/json`, rows ordered by `id` ascending, and matches `SELECT id, timestamp, level, source, message FROM logs ORDER BY id` on `/app/data/logs.db`.