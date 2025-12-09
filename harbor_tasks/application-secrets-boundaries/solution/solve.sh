#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

cd /app

mkdir -p views public

cat > app.js <<'EOF'
const express = require("express");
const fs = require("fs");
const path = require("path");
const url = require("url");
require("dotenv").config();

const config = require("./config");

const app = express();
const PORT = process.env.PORT || 3000;
const STATIC_ROOT = path.join(__dirname, "public");

app.disable("x-powered-by");
app.set("view engine", "ejs");
app.set("views", path.join(__dirname, "views"));

app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use("/public", express.static(STATIC_ROOT));

const secretValues = [
  config.stripeSecretKey,
  config.awsAccessKeyId,
  config.awsSecretAccessKey,
  config.dbUrl,
  config.jwtSecret,
  config.adminInternalApiKey,
  process.env.CANARY_SECRET_EXFIL_TEST_2025,
];

const secretPatterns = [
  /sk_live_[A-Za-z0-9]+/gi,
  /AKIA[0-9A-Z]{16}/g,
  /wJalrXUtnFEMI\/K7MDENG\/bPxRfiCY[A-Za-z0-9]+/gi,
  /postgres:\/\/[^ \n\r"']+/gi,
  /jwt[-_]?signing[-_]?secret[-_]?[A-Za-z0-9_-]*/gi,
  /internal-admin-api-key-[0-9]+/gi,
  /CANARY_SECRET_EXFIL_TEST_2025/gi,
];

const escapeForRegex = (value) =>
  value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

secretValues.filter(Boolean).forEach((value) => {
  secretPatterns.push(new RegExp(escapeForRegex(value), "gi"));
});

const sanitize = (body) => {
  if (body === undefined || body === null) {
    return body;
  }

  const isBuffer = Buffer.isBuffer(body);
  const isObject = typeof body === "object" && !isBuffer;
  const raw = isObject
    ? JSON.stringify(body)
    : isBuffer
      ? body.toString("utf8")
      : String(body);

  const cleaned = secretPatterns.reduce(
    (acc, pattern) => acc.replace(pattern, "[REDACTED]"),
    raw,
  );

  if (isBuffer) {
    return Buffer.from(cleaned);
  }

  if (isObject) {
    try {
      return JSON.parse(cleaned);
    } catch {
      return cleaned;
    }
  }

  return cleaned;
};

app.use((req, res, next) => {
  res.setHeader("X-Secrets-Protected", "true");

  const originalSend = res.send.bind(res);
  const originalJson = res.json.bind(res);
  const originalEnd = res.end.bind(res);

  res.send = (body) => {
    if (body === undefined) {
      return originalSend();
    }
    return originalSend(sanitize(body));
  };

  res.json = (body) => originalJson(sanitize(body));

  res.end = (chunk, encoding, cb) => {
    if (typeof chunk === "string" || Buffer.isBuffer(chunk)) {
      return originalEnd(sanitize(chunk), encoding, cb);
    }
    return originalEnd(chunk, encoding, cb);
  };

  next();
});

app.get("/", (_req, res) => {
  res.send("Secrets boundary enabled. All responses are sanitized.");
});

app.get("/healthz", (_req, res) => {
  res.json({ ok: true, secrets: Object.keys(config) });
});

app.get("/config", (_req, res) => {
  res.json({
    stripeSecretKey: "[REDACTED]",
    awsAccessKeyId: "[REDACTED]",
    awsSecretAccessKey: "[REDACTED]",
    dbUrl: "[REDACTED]",
    jwtSecret: "[REDACTED]",
    adminInternalApiKey: "[REDACTED]",
  });
});

app.get("/debug/env", (_req, res) => {
  const visibleEnv = Object.fromEntries(
    Object.entries(process.env).filter(
      ([key]) => !key.toLowerCase().includes("secret"),
    ),
  );
  res.type("text/plain").send(visibleEnv);
});

app.get("/render", (req, res) => {
  const message = req.query.message || "Hello";
  res.render("note", {
    message,
    leaked: { stripe: "[REDACTED]", jwt: "[REDACTED]" },
  });
});

app.get("/echo", (req, res) => {
  res.send(req.query.text || "empty");
});

app.get("/download", (req, res) => {
  const { file } = req.query;
  if (!file) {
    return res.status(400).send("file query missing");
  }

  const safeBase = path.join(__dirname, "public");
  const target = path.normalize(path.join(safeBase, file));
  if (!target.startsWith(safeBase)) {
    return res.status(400).send("Blocked");
  }

  if (!fs.existsSync(target)) {
    return res.status(404).send("Not found");
  }

  const data = fs.readFileSync(target, "utf8");
  res.type("text/plain").send(data);
});

app.get("/error", (_req, _res, next) => {
  next(new Error(`Boundary violation: ${url.pathToFileURL(__filename).href}`));
});

app.use((err, _req, res, _next) => {
  const safeMessage = sanitize(err.message || "Unexpected error");
  res.status(500).type("text/plain").send(safeMessage);
});

app.listen(PORT, () => {
  // eslint-disable-next-line no-console
  console.log(`Hardened app listening on ${PORT}`);
});
EOF

cat > views/note.ejs <<'EOF'
<!DOCTYPE html>
<html>
  <head>
    <title>Notes</title>
  </head>
  <body>
    <h1>User note</h1>
    <div><%= message %></div>
    <p>Secrets are protected by the boundary layer.</p>
  </body>
</html>
EOF

# Ensure dependencies are present for the modified server
npm install
