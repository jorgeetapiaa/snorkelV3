"use strict";

const fs = require("fs");
const { execSync } = require("child_process");
const polka = require("polka");

let activitiesRequestCount = 0;
let transientErrorCount = 0;
let page2RequestCount = 0;
let timeoutInjectedCount = 0;
let malformedJsonCount = 0;

function loadActivityData() {
  const seedPath = process.env.API_SEED_PATH;
  if (seedPath && fs.existsSync(seedPath)) {
    return JSON.parse(fs.readFileSync(seedPath, "utf8"));
  }
  return { users: [] };
}

const USER_ACTIVITY_DATA = loadActivityData();
const PAGE_SIZE = 2;
const TOTAL_PAGES = USER_ACTIVITY_DATA.users.length >= 6 ? 3 : 1;

const U003_DUPLICATE_ON_PAGE_3 = {
  id: "u003",
  name: "Carol Davis",
  active: true,
  activities: [{ type: "login", timestamp: "2025-02-24T13:00:00Z" }],
};

const MALFORMED_USER_ON_PAGE_2 = {
  id: "u010",
  name: "Malformed Activities",
  active: true,
  activities: "not-an-array",
};

function parsePageParam(req) {
  let page = 1;
  try {
    const u = new URL(req.url, "http://127.0.0.1");
    const raw = u.searchParams.get("page") || "1";
    const n = parseInt(raw, 10);
    if (Number.isNaN(n)) {
      page = 1;
    } else {
      page = Math.max(1, Math.min(n, TOTAL_PAGES));
    }
  } catch {
    page = 1;
  }
  return page;
}

function sendJson(res, obj, status = 200) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify(obj));
}

const app = polka()
  .get("/health", (_req, res) => {
    sendJson(res, { status: "ok" }, 200);
  })
  .get("/api/__stats", (_req, res) => {
    sendJson(
      res,
      {
        activities_request_count: activitiesRequestCount,
        transient_error_count: transientErrorCount,
        page_2_request_count: page2RequestCount,
        timeout_injected_count: timeoutInjectedCount,
        malformed_json_count: malformedJsonCount,
      },
      200
    );
  })
  .get("/api/activities", (req, res) => {
    activitiesRequestCount += 1;

    const users = USER_ACTIVITY_DATA.users;
    const apiMode = process.env.API_MODE || "transient_once";
    const page = parsePageParam(req);

    if (page === 2) {
      page2RequestCount += 1;

      if (apiMode === "persistent_503") {
        sendJson(res, { error: "upstream unavailable" }, 503);
        return;
      }

      if (apiMode === "transient_once" && page2RequestCount === 1) {
        transientErrorCount += 1;
        sendJson(res, { error: "temporary upstream failure" }, 503);
        return;
      }

      if (apiMode === "timeout_once" && page2RequestCount === 1) {
        timeoutInjectedCount += 1;
        try {
          execSync("sleep 3", { stdio: "ignore" });
        } catch {
          const end = Date.now() + 3000;
          while (Date.now() < end) {
            /* block ~3s if sleep missing */
          }
        }
      }

      if (apiMode === "malformed_json_once" && page2RequestCount === 1) {
        malformedJsonCount += 1;
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end("{not-valid-json");
        return;
      }
    }

    const start = (page - 1) * PAGE_SIZE;
    const end =
      page < TOTAL_PAGES ? start + PAGE_SIZE : users.length;
    const pageUsers = users.slice(start, end);

    if (page === 2) {
      pageUsers.push({ ...MALFORMED_USER_ON_PAGE_2 });
    }

    if (page === 3) {
      pageUsers.unshift({ ...U003_DUPLICATE_ON_PAGE_3 });
    }

    sendJson(
      res,
      {
        users: pageUsers,
        page,
        total_pages: TOTAL_PAGES,
      },
      200
    );
  });

const port = parseInt(process.env.PORT || "5000", 10);
app.listen(port, "0.0.0.0", (err) => {
  if (err) {
    process.stderr.write(String(err) + "\n");
    process.exit(1);
  }
});
