"use strict";

function parsePageParam(req, totalPages) {
  let page = 1;
  try {
    const u = new URL(req.url, "http://127.0.0.1");
    const raw = u.searchParams.get("page") || "1";
    const n = parseInt(raw, 10);
    if (Number.isNaN(n)) {
      page = 1;
    } else {
      page = Math.max(1, Math.min(n, totalPages));
    }
  } catch {
    page = 1;
  }
  return page;
}

module.exports = { parsePageParam };
