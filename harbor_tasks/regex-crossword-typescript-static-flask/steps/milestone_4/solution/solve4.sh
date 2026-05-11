#!/bin/bash
set -euo pipefail

# solve4: Add /api/solve endpoint and wire Solve button to display solution
# Server: add POST /api/solve that runs python3 /app/solver.py
# UI: on Solve click, fetch /api/solve, parse response, populate grid

cat > /app/server.js << 'JSSRV'
const http = require("http");
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");
const host = "0.0.0.0";
const port = Number(process.env.PORT || "3000");
const apiBase = process.env.API_BASE_URL || "http://127.0.0.1:5000";
const publicDir = "/app/public";
let cachedSolve = null;

function sendFile(res, filePath) {
  fs.readFile(filePath, (err, data) => {
    if (err) { res.writeHead(404); res.end("Not found"); return; }
    const ext = path.extname(filePath);
    const types = { ".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8" };
    res.writeHead(200, { "Content-Type": types[ext] || "application/octet-stream" });
    res.end(data);
  });
}

function proxyGet(req, res, url) {
  http.get(apiBase + url, (proxyRes) => {
    let body = "";
    proxyRes.on("data", (c) => body += c);
    proxyRes.on("end", () => {
      res.writeHead(proxyRes.statusCode || 200, { "Content-Type": "application/json" });
      res.end(body);
    });
  }).on("error", () => { res.writeHead(502); res.end('{"error":"API unavailable"}'); });
}

function runSolver() {
  return execSync("python3 /app/solver.py", { encoding: "utf8", timeout: 60000 });
}

const server = http.createServer((req, res) => {
  const url = req.url || "/";
  if (req.method === "GET" && url.startsWith("/api/") && url !== "/api/solve") {
    proxyGet(req, res, url);
    return;
  }
  if (req.method === "GET" && url === "/api/solve") {
    try {
      const out = cachedSolve || runSolver();
      cachedSolve = out;
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(out);
    } catch (e) {
      res.writeHead(500);
      res.end(JSON.stringify({ error: "Solver failed" }));
    }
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
try {
  cachedSolve = runSolver();
} catch (e) {
  // Keep startup resilient; endpoint retries solver on demand.
}
server.listen(port, host, () => console.log("Listening on " + host + ":" + port));
JSSRV

# Update crossword-ui.js to wire Solve button
cat > /app/public/crossword-ui.js << 'JSUI'
(function () {
  const gridEl = document.getElementById("grid");
  const solutionEl = document.getElementById("solution-display");
  const solveBtn = document.getElementById("solve-btn");

  let rows = 6, cols = 7;
  let rowPatterns = [], colPatterns = [];
  let gridCells = [];

  function createGrid() {
    gridEl.innerHTML = "";
    const cluesDiv = document.createElement("div");
    cluesDiv.textContent = "Row clues: " + (rowPatterns.length ? rowPatterns.join(" | ") : "loading...");
    gridEl.appendChild(cluesDiv);
    const colCluesDiv = document.createElement("div");
    colCluesDiv.textContent = "Col clues: " + (colPatterns.length ? colPatterns.join(" | ") : "loading...");
    gridEl.appendChild(colCluesDiv);
    gridEl.appendChild(document.createElement("br"));
    gridCells = [];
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
        gridCells.push(cell);
      }
      gridEl.appendChild(document.createElement("br"));
    }
  }

  function displayChar(ch) {
    if (ch === " " || ch === "\t") return "-";
    return ch || "";
  }

  function setGrid(solutionRows) {
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const idx = r * cols + c;
        gridCells[idx].textContent = displayChar(solutionRows[r][c]);
      }
    }
    solutionEl.textContent = solutionRows.map(function (line) {
      return line.split("").map(displayChar).join("");
    }).join("\n");
  }

  solveBtn.addEventListener("click", function () {
    fetch("/api/solve")
      .then(res => res.json())
      .then(data => {
        if (data.rows) setGrid(data.rows);
      })
      .catch(() => { solutionEl.textContent = "Solve failed"; });
  });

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
