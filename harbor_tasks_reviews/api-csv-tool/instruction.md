Build under `/app`: Express + SQLite, CSV export, and a small Python script that emits Superset-style JSON (no live Superset).

Ship so this passes static checks: `/app/package.json` pins versions (no `^` or `~`), lists `express` and `better-sqlite3` or `sqlite3`, defines `start` without a `PORT=` prefix in the script line—use 3000 in code when `PORT` is unset. Server lives in `.js` or `.ts` under `/app`, imports `express`, and includes the literal `/app/data/logs.db`. Day-to-day: `cd /app`, `npm install`, `npm start`.


1. API + SQLite

Database lives at `/app/data/logs.db` inside `/app/data`. Table `logs`: columns `id`, `timestamp`, `level`, `source`, `message`; `id` is INTEGER or INT primary key; the other four are TEXT.

Endpoints: `GET /api/health` returns 200, response `Content-Type` includes `application/json`, body includes `"status": "ok"`. `POST /api/logs` accepts a JSON object or array of objects; each log needs `timestamp`, `level`, `source`, `message`; bad JSON or missing fields → 4xx; on success 201 with `Content-Type` including `application/json`, single-object bodies include `"ok": true`, array bodies include `"count"` equal to the array length. `GET /api/logs` returns a JSON array, `Content-Type` includes `application/json`, rows ordered by `id` ascending, and matches `SELECT id, timestamp, level, source, message FROM logs ORDER BY id` on `/app/data/logs.db`.

2. CSV export

Endpoint: `GET /api/logs/csv`: `Content-Type` includes `text/csv`, header row exactly `id,timestamp,level,source,message`, data rows same order as that SELECT, with real CSV escaping for commas, quotes, and embedded newlines. The file `/app/output/logs.csv` must exist and parse the same as that HTTP response.

3. Superset automation

Put the script at `/app/scripts/superset_automate.py`. Its source must contain the substring `/app/output` and `/app/output/logs.csv` (so inputs are explicit). It must read CSV from `/app/output/logs.csv`.

`python3 /app/scripts/superset_automate.py` must exit with status 0. Deleting `/app/output/logs_dataset.json` and `/app/output/superset_done.txt` then re-running must recreate both.

Emit `/app/output/logs_dataset.json` with `table_name` `"logs"`, a string `schema`, and `columns` as objects with `column_name` and `type`, covering at least `id`, `timestamp`, `level`, `source`, `message`. Every listed `column_name` must exist on `logs` in `/app/data/logs.db`; each `type` must match that table’s declared types from `PRAGMA table_info(logs)`. Either set `database_uri` exactly to `sqlite:////app/data/logs.db` or set `database_id` to an integer. Write `/app/output/superset_done.txt` so the content equals `ok` after strip (e.g. a single line `ok`).
