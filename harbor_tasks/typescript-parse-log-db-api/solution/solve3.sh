#!/usr/bin/env bash
# Oracle solution for milestone 3: Persist to SQLite and Export CSV.

set -euo pipefail

cat > /app/ParseLogActivityCsv.ts <<'EOF'
const fs = require("fs");
const path = require("path");
const Database = require("better-sqlite3");

const DEFAULT_API_BASE_URL = "http://127.0.0.1:5000";
const LOGS_DIR = "/app/data/logs";
const DATA_DIR = "/app/data";
const OUTPUT_DIR = "/app/output";
const OUTPUT_CSV = path.join(OUTPUT_DIR, "user_activity.csv");
const DB_PATH = path.join(DATA_DIR, "etl.db");
const RETRYABLE_STATUS = new Set([429, 500, 502, 503, 504]);
const MAX_RETRIES = 3;
const BASE_BACKOFF_MS = 200;

interface ActivityCounts {
  login: number;
  page_view: number;
  download: number;
  logout: number;
}

interface ActivityEntry {
  type: string;
  timestamp: string;
}

function trimTrailingSlash(value: string): string {
  while (value.endsWith("/")) value = value.slice(0, -1);
  return value;
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function parseLogs(): Map<string, { counts: ActivityCounts; activities: ActivityEntry[] }> {
  const agg = new Map<string, { counts: ActivityCounts; activities: ActivityEntry[] }>();
  if (!fs.existsSync(LOGS_DIR)) return agg;

  const files = fs.readdirSync(LOGS_DIR).filter((f: string) => f.endsWith(".ndjson") || f.endsWith(".jsonl") || f.endsWith(".json"));
  for (const file of files) {
    const content = fs.readFileSync(path.join(LOGS_DIR, file), "utf-8");
    for (const line of content.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      try {
        const obj = JSON.parse(trimmed);
        if (!obj || typeof obj.user_id !== "string") continue;
        const uid = obj.user_id;
        const atype = typeof obj.activity_type === "string" ? obj.activity_type : obj.type;
        const ts = typeof obj.timestamp === "string" ? obj.timestamp : "";
        if (!atype || !["login", "page_view", "download", "logout"].includes(atype)) continue;

        let entry = agg.get(uid);
        if (!entry) {
          entry = {
            counts: { login: 0, page_view: 0, download: 0, logout: 0 },
            activities: [],
          };
          agg.set(uid, entry);
        }
        (entry.counts as Record<string, number>)[atype] += 1;
        entry.activities.push({ type: atype, timestamp: ts });
      } catch {
        /* skip malformed lines */
      }
    }
  }
  return agg;
}

async function fetchUser(apiBaseUrl: string, userId: string): Promise<{ id: string; name: string; active: boolean } | null> {
  for (let attempt = 1; attempt <= MAX_RETRIES + 1; attempt++) {
    const res = await fetch(`${apiBaseUrl}/api/users/${encodeURIComponent(userId)}`);
    if (res.status === 200) {
      const text = await res.text();
      try {
        const data = JSON.parse(text);
        if (data && typeof data.id === "string") {
          return {
            id: data.id,
            name: data.name != null ? String(data.name) : "",
            active: Boolean(data.active),
          };
        }
      } catch {
        process.stderr.write(`API returned malformed JSON for user ${userId}\n`);
        process.exit(1);
      }
    }
    if (RETRYABLE_STATUS.has(res.status) && attempt <= MAX_RETRIES) {
      await sleep(BASE_BACKOFF_MS * attempt);
      continue;
    }
    if (RETRYABLE_STATUS.has(res.status)) {
      process.stderr.write(`Failed to fetch user ${userId} after retries: HTTP ${res.status} (transient error)\n`);
      process.exit(1);
    }
    process.stderr.write(`API returned non-retryable HTTP ${res.status} for user ${userId}\n`);
    process.exit(1);
  }
  return null;
}

function csvEscape(value: string): string {
  const s = String(value ?? "");
  const needsQuotes = s.includes(",") || s.includes('"') || s.includes("\n") || s.includes("\r");
  return needsQuotes ? '"' + s.replace(/"/g, '""') + '"' : s;
}

async function main(): Promise<void> {
  const apiBaseUrl = trimTrailingSlash(process.env.API_BASE_URL || DEFAULT_API_BASE_URL);
  const agg = parseLogs();

  const users: { userId: string; userName: string; active: boolean; activities: ActivityEntry[] }[] = [];
  for (const [userId, entry] of agg) {
    const user = await fetchUser(apiBaseUrl, userId);
    if (!user) continue;
    users.push({
      userId: user.id,
      userName: user.name,
      active: user.active,
      activities: entry.activities,
    });
  }

  fs.mkdirSync(DATA_DIR, { recursive: true });
  if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH);

  const db = new Database(DB_PATH);
  db.pragma("journal_mode = WAL");
  db.exec(`
    CREATE TABLE users (
      user_id TEXT PRIMARY KEY,
      user_name TEXT NOT NULL,
      active INTEGER NOT NULL
    );
    CREATE TABLE activities (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT NOT NULL,
      activity_type TEXT NOT NULL,
      timestamp TEXT
    );
  `);

  const insertUser = db.prepare("INSERT INTO users (user_id, user_name, active) VALUES (?, ?, ?)");
  const insertActivity = db.prepare("INSERT INTO activities (user_id, activity_type, timestamp) VALUES (?, ?, ?)");

  const tx = db.transaction(() => {
    for (const u of users) {
      insertUser.run(u.userId, u.userName, u.active ? 1 : 0);
      for (const a of u.activities) {
        insertActivity.run(u.userId, a.type, a.timestamp || null);
      }
    }
  });
  tx();

  const rows = db
    .prepare(
      `
    SELECT
      u.user_id AS userId,
      u.user_name AS userName,
      COALESCE(SUM(CASE WHEN a.activity_type = 'login' THEN 1 ELSE 0 END), 0) AS loginCount,
      COALESCE(SUM(CASE WHEN a.activity_type = 'page_view' THEN 1 ELSE 0 END), 0) AS pageViewCount,
      COALESCE(SUM(CASE WHEN a.activity_type = 'download' THEN 1 ELSE 0 END), 0) AS downloadCount,
      COALESCE(SUM(CASE WHEN a.activity_type = 'logout' THEN 1 ELSE 0 END), 0) AS logoutCount
    FROM users u
    LEFT JOIN activities a ON a.user_id = u.user_id
    WHERE u.active = 1
    GROUP BY u.user_id, u.user_name
    ORDER BY
      (COALESCE(SUM(CASE WHEN a.activity_type = 'login' THEN 1 ELSE 0 END), 0)
       + COALESCE(SUM(CASE WHEN a.activity_type = 'page_view' THEN 1 ELSE 0 END), 0)
       + COALESCE(SUM(CASE WHEN a.activity_type = 'download' THEN 1 ELSE 0 END), 0)
       + COALESCE(SUM(CASE WHEN a.activity_type = 'logout' THEN 1 ELSE 0 END), 0)) DESC,
      u.user_name ASC,
      u.user_id ASC
  `
    )
    .all() as { userId: string; userName: string; loginCount: number; pageViewCount: number; downloadCount: number; logoutCount: number }[];

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const lines = [
    ["user_id", "user_name", "login_count", "page_view_count", "download_count", "logout_count"].map(csvEscape).join(","),
    ...rows.map((r) =>
      [r.userId, r.userName ?? "", r.loginCount, r.pageViewCount, r.downloadCount, r.logoutCount]
        .map((v) => csvEscape(String(v)))
        .join(",")
    ),
  ];
  fs.writeFileSync(OUTPUT_CSV, lines.join("\n") + "\n", "utf-8");
  db.close();
}

main();
EOF
