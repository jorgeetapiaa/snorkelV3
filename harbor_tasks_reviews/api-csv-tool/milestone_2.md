2. CSV export

Endpoint: `GET /api/logs/csv`: `Content-Type` includes `text/csv`, header row exactly `id,timestamp,level,source,message`, data rows same order as that SELECT, with real CSV escaping for commas, quotes, and embedded newlines. The file `/app/output/logs.csv` must exist and parse the same as that HTTP response.