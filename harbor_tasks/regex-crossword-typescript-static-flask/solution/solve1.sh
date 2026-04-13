#!/bin/bash
set -euo pipefail

mkdir -p /app/public

cat > /app/server.js << 'JSEOF'
const http = require("http");
const fs = require("fs");
const path = require("path");

const host = "0.0.0.0";
const port = Number(process.env.PORT || "3000");
const publicDir = "/app/public";

function sendFile(res, filePath) {
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404);
      res.end("Not found");
      return;
    }
    const ext = path.extname(filePath);
    const types = {
      ".html": "text/html; charset=utf-8",
      ".js": "application/javascript; charset=utf-8",
      ".css": "text/css; charset=utf-8",
    };
    res.writeHead(200, { "Content-Type": types[ext] || "application/octet-stream" });
    res.end(data);
  });
}

const server = http.createServer((req, res) => {
  const url = req.url || "/";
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

server.listen(port, host, () => {
  console.log(`Crossword server listening on ${host}:${port}`);
});
JSEOF

cat > /app/public/index.html << 'HTMLEOF'
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Regex Crossword</title>
  <style>
    #solution-display {
      min-height: 1.25rem;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <h1>Regex Crossword</h1>
  <div data-testid="crossword-grid" id="grid"></div>
  <div data-testid="solution-display" id="solution-display">Waiting to solve...</div>
  <button data-testid="solve-btn" id="solve-btn">Solve</button>
  <script src="/crossword-ui.js"></script>
</body>
</html>
HTMLEOF

cat > /app/public/crossword-ui.js << 'JSUI'
(function () {
  const API_BASE = document.body.dataset.apiBase || "http://127.0.0.1:5000";
  const gridEl = document.getElementById("grid");
  const solutionEl = document.getElementById("solution-display");
  const solveBtn = document.getElementById("solve-btn");

  let rows = 6, cols = 7;
  let rowPatterns = [], colPatterns = [];

  function createGrid() {
    gridEl.innerHTML = "";
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const cell = document.createElement("span");
        cell.dataset.testid = `cell-${r}-${c}`;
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
  createGrid();
})();
JSUI
