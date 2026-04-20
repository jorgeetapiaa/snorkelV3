"use strict";

const fs = require("fs");
const path = require("path");

const CSV_PATH = path.join("/app", "output", "user_activity.csv");

function handler(_req, res) {
  fs.readFile(CSV_PATH, (err, data) => {
    if (err) {
      res.writeHead(404, {
        "Content-Type": "application/json; charset=utf-8",
        "Access-Control-Allow-Origin": "*",
      });
      res.end(JSON.stringify({ error: "user_activity.csv not found" }));
      return;
    }
    res.writeHead(200, {
      "Content-Type": "text/csv; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": "no-store",
    });
    res.end(data);
  });
}

module.exports = { handler };
