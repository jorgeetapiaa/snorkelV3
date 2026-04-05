/**
 * Express API serving paginated user activity data for TypeScript ETL task.
 */

const express = require("express");
const fs = require("fs");

const app = express();

let activitiesRequestCount = 0;
let transientErrorCount = 0;
let page2RequestCount = 0;
let timeoutInjectedCount = 0;
let malformedJsonCount = 0;
let page2FirstRequestTs = null;
let page2SecondRequestTs = null;

function loadActivityData() {
  const seedPath = process.env.API_SEED_PATH;
  if (seedPath && fs.existsSync(seedPath)) {
    const data = fs.readFileSync(seedPath, "utf-8");
    return JSON.parse(data);
  }
  return { users: [] };
}

const USER_ACTIVITY_DATA = loadActivityData();
const PAGE_SIZE = 2;
const TOTAL_PAGES =
  USER_ACTIVITY_DATA.users.length >= 6 ? 3 : 1;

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

app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

app.get("/api/activities", (req, res) => {
  activitiesRequestCount += 1;

  const users = USER_ACTIVITY_DATA.users;
  const apiMode = process.env.API_MODE || "transient_once";
  let page = parseInt(req.query.page || "1", 10);
  if (isNaN(page) || page < 1) page = 1;
  page = Math.min(page, TOTAL_PAGES);

  if (page === 2) {
    page2RequestCount += 1;
    const now = Date.now() / 1000;
    if (page2RequestCount === 1) {
      page2FirstRequestTs = now;
    } else if (page2RequestCount === 2) {
      page2SecondRequestTs = now;
    }

    if (apiMode === "persistent_503") {
      return res.status(503).json({ error: "upstream unavailable" });
    }

    if (apiMode === "transient_once" && page2RequestCount === 1) {
      transientErrorCount += 1;
      return res.status(503).json({ error: "temporary upstream failure" });
    }

    if (apiMode === "transient_429_once" && page2RequestCount === 1) {
      transientErrorCount += 1;
      return res.status(429).json({ error: "rate limit exceeded" });
    }

    if (apiMode === "timeout_once" && page2RequestCount === 1) {
      timeoutInjectedCount += 1;
      setTimeout(() => {
        sendActivitiesPage(res, users, page);
      }, 3000);
      return;
    }

    if (apiMode === "malformed_json_once" && page2RequestCount === 1) {
      malformedJsonCount += 1;
      return res
        .status(200)
        .contentType("application/json")
        .send("{not-valid-json");
    }
  }

  sendActivitiesPage(res, users, page);
});

function sendActivitiesPage(res, users, page) {
  const start = (page - 1) * PAGE_SIZE;
  const end =
    page < TOTAL_PAGES ? start + PAGE_SIZE : users.length;
  const pageUsers = users.slice(start, end).map((u) => ({ ...u }));

  if (page === 2) {
    pageUsers.push({ ...MALFORMED_USER_ON_PAGE_2 });
  }

  if (page === 3) {
    pageUsers.unshift({ ...U003_DUPLICATE_ON_PAGE_3 });
  }

  res.json({
    users: pageUsers,
    page,
    total_pages: TOTAL_PAGES,
  });
}

app.get("/api/__stats", (req, res) => {
  let page2RetryDelayMs = null;
  if (page2FirstRequestTs != null && page2SecondRequestTs != null) {
    page2RetryDelayMs = Math.round(
      (page2SecondRequestTs - page2FirstRequestTs) * 1000
    );
  }
  res.json({
    activities_request_count: activitiesRequestCount,
    transient_error_count: transientErrorCount,
    page_2_request_count: page2RequestCount,
    timeout_injected_count: timeoutInjectedCount,
    malformed_json_count: malformedJsonCount,
    page_2_retry_delay_ms: page2RetryDelayMs,
  });
});

const port = parseInt(process.env.PORT || "5000", 10);
app.listen(port, "0.0.0.0", () => {
  console.error(`API server listening on port ${port}`);
});
