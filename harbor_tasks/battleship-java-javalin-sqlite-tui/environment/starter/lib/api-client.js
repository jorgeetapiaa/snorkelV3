"use strict";

const { getApiBaseUrl } = require("./env");

function joinUrl(base, path) {
  const b = base.replace(/\/$/, "");
  const p = path.startsWith("/") ? path : `/${path}`;
  return `${b}${p}`;
}

/**
 * Fetch JSON from the API base URL + path.
 * @param {string} path
 * @param {RequestInit} [options]
 */
async function fetchJson(path, options = {}) {
  const url = joinUrl(getApiBaseUrl(), path);
  const headers = {
    Accept: "application/json",
    ...options.headers,
  };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(url, { ...options, headers });
  const text = await res.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { raw: text };
    }
  }
  return { ok: res.ok, status: res.status, data };
}

module.exports = { fetchJson, joinUrl };
