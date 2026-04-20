"use strict";

const fs = require("fs");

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

module.exports = {
  USER_ACTIVITY_DATA,
  PAGE_SIZE,
  TOTAL_PAGES,
};
