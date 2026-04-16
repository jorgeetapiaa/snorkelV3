#!/bin/bash
# Oracle solution for milestone 1: Build API for Log Data Ingestion.
# Creates the Node.js app from scratch via shell, then starts it and ingests logs.
set -e

cd /app
mkdir -p /app/data /app/output /app/src /app/scripts

# Create package.json
cat > /app/package.json << 'PKG'
{
  "name": "log-ingestion-api",
  "version": "1.0.0",
  "main": "src/server.js",
  "scripts": { "start": "node src/server.js" },
  "dependencies": { "better-sqlite3": "11.6.0", "express": "4.21.2" }
}
PKG

# Create server.js
cat > /app/src/server.js << 'SRV'
const express = require('express');
const Database = require('better-sqlite3');
const path = require('path');
const fs = require('fs');

const DB_PATH = '/app/data/logs.db';
const PORT = process.env.PORT || 3000;

const dataDir = path.dirname(DB_PATH);
if (!fs.existsSync(dataDir)) fs.mkdirSync(dataDir, { recursive: true });

const db = new Database(DB_PATH);
db.exec(`CREATE TABLE IF NOT EXISTS logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  timestamp TEXT NOT NULL, level TEXT NOT NULL,
  source TEXT NOT NULL, message TEXT NOT NULL
)`);

const app = express();
app.use(express.json());

app.get('/api/health', (_, res) => res.json({ status: 'ok' }));
app.get('/api/logs', (_, res) => {
  res.json(db.prepare('SELECT id, timestamp, level, source, message FROM logs ORDER BY id').all());
});
function validLog(e) {
  return e && e.timestamp != null && e.level != null && e.source != null && e.message != null;
}
app.post('/api/logs', (req, res) => {
  const entries = Array.isArray(req.body) ? req.body : [req.body];
  for (const e of entries) {
    if (!validLog(e)) return res.status(400).json({ error: 'Missing required fields: timestamp, level, source, message' });
  }
  const ins = db.prepare('INSERT INTO logs (timestamp, level, source, message) VALUES (?, ?, ?, ?)');
  const run = db.transaction((items) => {
    for (const i of items) ins.run(String(i.timestamp), String(i.level), String(i.source), String(i.message));
  });
  run(entries);
  res.status(201).json({ ok: true, count: entries.length });
});
function esc(v) {
  const s = String(v ?? '');
  return (s.includes(',') || s.includes('"') || /\r?\n/.test(s)) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
app.get('/api/logs/csv', (_, res) => {
  const rows = db.prepare('SELECT id, timestamp, level, source, message FROM logs ORDER BY id').all();
  const csv = ['id,timestamp,level,source,message', ...rows.map(r => [r.id, r.timestamp, r.level, r.source, r.message].map(esc).join(','))].join('\n');
  res.setHeader('Content-Type', 'text/csv');
  res.send(csv);
});
app.listen(PORT, () => console.log('Server on port', PORT));
SRV

# Start server (dependencies are preinstalled during Docker build)
nohup node src/server.js > /tmp/server.log 2>&1 &

for i in $(seq 1 30); do
  if curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3000/api/health 2>/dev/null | grep -q 200; then break; fi
  sleep 1
  [ $i -eq 30 ] && { cat /tmp/server.log; exit 1; }
done

# Ingest sample logs
curl -s -X POST http://127.0.0.1:3000/api/logs -H "Content-Type: application/json" -d '[
  {"timestamp":"2024-03-23T10:00:00Z","level":"INFO","source":"api","message":"Server started"},
  {"timestamp":"2024-03-23T10:01:15Z","level":"WARN","source":"auth","message":"Rate limit approaching"},
  {"timestamp":"2024-03-23T10:02:30Z","level":"ERROR","source":"db","message":"Connection timeout"}
]'

echo ""
echo "Milestone 1 complete: Logs ingested"
