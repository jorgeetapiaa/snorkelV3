"use strict";

const { API_BASE_URL } = require("./constants");

/**
 * Call the Battleship API. Returns the parsed JSON response body.
 * Throws on non-2xx responses.
 *
 * @param {string} path   - API path (e.g. "/register").
 * @param {string} method - HTTP method (default "GET").
 * @param {*}      body   - Request body (will be JSON-stringified).
 * @returns {Promise<object>}
 */
async function callApi(path, method = "GET", body = undefined) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const res = await fetch(`${API_BASE_URL}${path}`, options);
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    console.error(JSON.stringify(data));
    process.exit(1);
  }
  return data;
}

module.exports = { callApi };
