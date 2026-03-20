#!/usr/bin/env bash
# Oracle solution for milestone 2: Aggregate and Enrich.
# Extends solve1 with full aggregation, API enrichment, retry, and CSV output.

set -euo pipefail

cat > /app/ParseLogActivityCsv.ts <<'EOF'
const fs = require("fs");
const path = require("path");

const DEFAULT_API_BASE_URL = "http://127.0.0.1:5000";
const LOGS_DIR = "/app/data/logs";
const OUTPUT_DIR = "/app/output";
const OUTPUT_CSV = path.join(OUTPUT_DIR, "user_activity.csv");
const RETRYABLE_STATUS = new Set([429, 500, 502, 503, 504]);
const MAX_RETRIES = 3;
const BASE_BACKOFF_MS = 200;

interface ActivityCounts {
  login: number;
  page_view: number;
  download: number;
  logout: number;
}

function trimTrailingSlash(value: string): string {
  while (value.endsWith("/")) value = value.slice(0, -1);
  return value;
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function parseLogs(): Map<string, ActivityCounts> {
  const agg = new Map<string, ActivityCounts>();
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
        if (!atype || !["login", "page_view", "download", "logout"].includes(atype)) continue;

        let counts = agg.get(uid);
        if (!counts) {
          counts = { login: 0, page_view: 0, download: 0, logout: 0 };
          agg.set(uid, counts);
        }
        (counts as Record<string, number>)[atype] += 1;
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

  const rows: { userId: string; userName: string; counts: ActivityCounts }[] = [];
  for (const [userId, counts] of agg) {
    const user = await fetchUser(apiBaseUrl, userId);
    if (!user || !user.active) continue;
    rows.push({ userId: user.id, userName: user.name, counts });
  }

  const total = (c: ActivityCounts) => c.login + c.page_view + c.download + c.logout;
  rows.sort((a, b) => {
    const ta = total(a.counts);
    const tb = total(b.counts);
    if (tb !== ta) return tb - ta;
    if (a.userName !== b.userName) return a.userName.localeCompare(b.userName);
    return a.userId.localeCompare(b.userId);
  });

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const lines = [
    ["user_id", "user_name", "login_count", "page_view_count", "download_count", "logout_count"].map(csvEscape).join(","),
    ...rows.map((r) =>
      [r.userId, r.userName, r.counts.login, r.counts.page_view, r.counts.download, r.counts.logout]
        .map((v) => csvEscape(String(v)))
        .join(",")
    ),
  ];
  fs.writeFileSync(OUTPUT_CSV, lines.join("\n") + "\n", "utf-8");
}

main();
EOF
