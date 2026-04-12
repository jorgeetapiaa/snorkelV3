"use strict";

function apiBaseUrl() {
  return process.env.API_BASE_URL || "http://127.0.0.1:5000";
}

module.exports = { apiBaseUrl };
