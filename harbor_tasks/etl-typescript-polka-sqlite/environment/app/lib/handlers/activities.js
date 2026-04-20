"use strict";

const { execSync } = require("child_process");
const { sendJson } = require("../json");
const { parsePageParam } = require("../page");
const { USER_ACTIVITY_DATA, PAGE_SIZE, TOTAL_PAGES } = require("../seed");
const {
  U003_DUPLICATE_ON_PAGE_3,
  MALFORMED_USER_ON_PAGE_2,
} = require("../fixtures");
const counters = require("../counters");

function handler(req, res) {
  counters.bumpActivitiesRequest();

  const users = USER_ACTIVITY_DATA.users;
  const apiMode = process.env.API_MODE || "transient_once";
  const page = parsePageParam(req, TOTAL_PAGES);

  if (page === 2) {
    counters.bumpPage2();
    const page2RequestCount = counters.getPage2RequestCount();

    if (apiMode === "persistent_503") {
      sendJson(res, { error: "upstream unavailable" }, 503);
      return;
    }

    if (apiMode === "transient_once" && page2RequestCount === 1) {
      counters.bumpTransientError();
      sendJson(res, { error: "temporary upstream failure" }, 503);
      return;
    }

    if (apiMode === "timeout_once" && page2RequestCount === 1) {
      counters.bumpTimeoutInjected();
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
      counters.bumpMalformedJson();
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end("{not-valid-json");
      return;
    }
  }

  const start = (page - 1) * PAGE_SIZE;
  const end = page < TOTAL_PAGES ? start + PAGE_SIZE : users.length;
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
}

module.exports = { handler };
