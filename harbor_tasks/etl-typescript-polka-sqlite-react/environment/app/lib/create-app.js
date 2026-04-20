"use strict";

const polka = require("polka");
const health = require("./handlers/health");
const stats = require("./handlers/stats");
const activities = require("./handlers/activities");
const csv = require("./handlers/csv");

function createApp() {
  return polka()
    .get("/health", health.handler)
    .get("/api/__stats", stats.handler)
    .get("/api/activities", activities.handler)
    .get("/api/user-activity.csv", csv.handler);
}

module.exports = { createApp };
