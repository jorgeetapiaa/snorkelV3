#!/bin/bash
set -euo pipefail

# Update server.js to proxy /api/* to clues API
cat > /app/server.js << 'JSSRV'
const http = require("http");
const fs = require("fs");
const path = require("path");
const host = "0.0.0.0";
const port = Number(process.env.PORT || "3000");
const apiBase = process.env.API_BASE_URL || "http://127.0.0.1:5000";
const publicDir = "/app/public";

function sendFile(res, filePath) {
  fs.readFile(filePath, (err, data) => {
    if (err) { res.writeHead(404); res.end("Not found"); return; }
    const ext = path.extname(filePath);
    const types = { ".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8" };
    res.writeHead(200, { "Content-Type": types[ext] || "application/octet-stream" });
    res.end(data);
  });
}

const server = http.createServer((req, res) => {
  const url = req.url || "/";
  if (req.method === "GET" && url.startsWith("/api/")) {
    http.get(apiBase + url, (proxyRes) => {
      let body = "";
      proxyRes.on("data", (c) => body += c);
      proxyRes.on("end", () => {
        res.writeHead(proxyRes.statusCode || 200, { "Content-Type": "application/json" });
        res.end(body);
      });
    }).on("error", () => { res.writeHead(502); res.end('{"error":"API unavailable"}'); });
    return;
  }
  if (req.method === "GET" && (url === "/" || url === "/index.html")) {
    sendFile(res, path.join(publicDir, "index.html"));
    return;
  }
  if (req.method === "GET" && url === "/crossword-ui.js") {
    sendFile(res, path.join(publicDir, "crossword-ui.js"));
    return;
  }
  res.writeHead(404);
  res.end("Not found");
});
server.listen(port, host, () => console.log("Listening on " + host + ":" + port));
JSSRV

# Add API fetch and clue display - fetch from same origin (proxied)
cat > /app/public/crossword-ui.js << 'JSUI'
(function () {
  const API_BASE = "";  // Same origin - server proxies /api to clues API
  const gridEl = document.getElementById("grid");
  const solutionEl = document.getElementById("solution-display");
  const solveBtn = document.getElementById("solve-btn");

  let rows = 6, cols = 7;
  let rowPatterns = [], colPatterns = [];

  function createGrid() {
    gridEl.innerHTML = "";
    gridEl.appendChild(document.createElement("div")).textContent = "Row clues: " + (rowPatterns.length ? rowPatterns.join(" | ") : "loading...");
    gridEl.appendChild(document.createElement("br"));
    gridEl.appendChild(document.createElement("div")).textContent = "Col clues: " + (colPatterns.length ? colPatterns.join(" | ") : "loading...");
    gridEl.appendChild(document.createElement("br"));
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const cell = document.createElement("span");
        cell.dataset.testid = "cell-" + r + "-" + c;
        cell.textContent = "";
        cell.style.display = "inline-block";
        cell.style.width = "24px";
        cell.style.height = "24px";
        cell.style.border = "1px solid #999";
        cell.style.textAlign = "center";
        cell.style.lineHeight = "24px";
        gridEl.appendChild(cell);
      }
      gridEl.appendChild(document.createElement("br"));
    }
  }

  fetch("/api/board")
    .then(res => res.json())
    .then(data => {
      rowPatterns = data.row_patterns || [];
      colPatterns = data.col_patterns || [];
      rows = data.rows || 6;
      cols = data.cols || 7;
      createGrid();
    })
    .catch(() => { createGrid(); });
})();
JSUI
