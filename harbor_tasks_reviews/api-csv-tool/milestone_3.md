3. Superset automation

Put the script at `/app/scripts/superset_automate.py`. Its source must contain the substring `/app/output` and `/app/output/logs.csv` (so inputs are explicit). It must read CSV from `/app/output/logs.csv`.

`python3 /app/scripts/superset_automate.py` must exit with status 0. Deleting `/app/output/logs_dataset.json` and `/app/output/superset_done.txt` then re-running must recreate both.

Emit `/app/output/logs_dataset.json` with `table_name` `"logs"`, a string `schema`, and `columns` as objects with `column_name` and `type`, covering at least `id`, `timestamp`, `level`, `source`, `message`. Every listed `column_name` must exist on `logs` in `/app/data/logs.db`; each `type` must match that table’s declared types from `PRAGMA table_info(logs)`. Either set `database_uri` exactly to `sqlite:////app/data/logs.db` or set `database_id` to an integer. Write `/app/output/superset_done.txt` so the content equals `ok` after strip (e.g. a single line `ok`).