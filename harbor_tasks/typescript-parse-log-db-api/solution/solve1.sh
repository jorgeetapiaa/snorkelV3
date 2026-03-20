#!/usr/bin/env bash
# Oracle solution for milestone 1: Parse Logs and Connect to API.

set -euo pipefail

cat > /app/ParseLogActivityCsv.ts <<'EOF'
const fs = require("fs");
const path = require("path");

const DEFAULT_API_BASE_URL = "http://127.0.0.1:5000";
const LOGS_DIR = "/app/data/logs";

function trimTrailingSlash(value: string): string {
  while (value.endsWith("/")) value = value.slice(0, -1);
  return value;
}

async function main(): Promise<void> {
  const apiBaseUrl = trimTrailingSlash(process.env.API_BASE_URL || DEFAULT_API_BASE_URL);

  if (!fs.existsSync(LOGS_DIR)) {
    process.stderr.write("Logs directory not found\n");
    process.exit(1);
  }

  const files = fs.readdirSync(LOGS_DIR).filter((f: string) => f.endsWith(".ndjson") || f.endsWith(".jsonl") || f.endsWith(".json"));
  const userIds = new Set<string>();

  for (const file of files) {
    const content = fs.readFileSync(path.join(LOGS_DIR, file), "utf-8");
    for (const line of content.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      try {
        const obj = JSON.parse(trimmed);
        if (obj && typeof obj.user_id === "string") userIds.add(obj.user_id);
      } catch {
        /* skip malformed lines */
      }
    }
  }

  const firstUserId = Array.from(userIds)[0];
  if (!firstUserId) {
    process.stderr.write("No users found in logs\n");
    process.exit(1);
  }

  const res = await fetch(`${apiBaseUrl}/api/users/${encodeURIComponent(firstUserId)}`);
  if (!res.ok) {
    process.stderr.write(`API request failed: ${res.status}\n`);
    process.exit(1);
  }
  const data = await res.json();
  if (!data || typeof data.id !== "string") {
    process.stderr.write("Invalid API response\n");
    process.exit(1);
  }
}

main();
EOF
