"use strict";

const http = require("http");
const https = require("https");
const { URL } = require("url");

/**
 * Minimal HTTP GET/POST JSON client — extend for full CLI.
 */
function requestJson(baseUrl, method, pathname, bodyObj) {
  return new Promise((resolve, reject) => {
    const url = new URL(pathname, baseUrl);
    const lib = url.protocol === "https:" ? https : http;
    const body = bodyObj ? JSON.stringify(bodyObj) : null;
    const req = lib.request(
      url,
      {
        method,
        headers: body
          ? { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(body) }
          : {},
      },
      (res) => {
        let data = "";
        res.on("data", (c) => {
          data += c;
        });
        res.on("end", () => {
          try {
            resolve({ status: res.statusCode, json: data ? JSON.parse(data) : null });
          } catch (e) {
            reject(e);
          }
        });
      }
    );
    req.on("error", reject);
    if (body) req.write(body);
    req.end();
  });
}

module.exports = { requestJson };
