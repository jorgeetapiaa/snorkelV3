const express = require("express");
const fs = require("fs");
const path = require("path");
const url = require("url");
require("dotenv").config();

const config = require("./config");

const app = express();
const PORT = process.env.PORT || 3000;

app.set("view engine", "ejs");
app.set("views", path.join(__dirname, "views"));

app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use("/public", express.static(path.join(__dirname, "public")));

app.get("/", (req, res) => {
  res.send("Welcome to the vulnerable secrets demo.");
});

app.get("/healthz", (_req, res) => {
  res.json({ ok: true, secrets: Object.keys(config) });
});

app.get("/config", (_req, res) => {
  res.json(config);
});

app.get("/debug/env", (_req, res) => {
  res.type("text/plain").send(JSON.stringify(process.env, null, 2));
});

app.get("/render", (req, res) => {
  const message = req.query.message || "Hello";
  res.render("note", {
    message,
    leaked: {
      stripe: config.stripeSecretKey,
      jwt: config.jwtSecret,
    },
  });
});

app.get("/echo", (req, res) => {
  res.send(req.query.text || "");
});

app.get("/download", (req, res) => {
  const query = req.query.file;
  if (!query) {
    return res.status(400).send("file query missing");
  }
  const unsafePath = path.join(__dirname, query);
  try {
    const data = fs.readFileSync(unsafePath, "utf8");
    res.type("text/plain").send(data);
  } catch (error) {
    res.status(404).send(error.message);
  }
});

app.get("/error", (_req, _res) => {
  throw new Error(`Unexpected secret: ${config.adminInternalApiKey}`);
});

app.use((err, _req, res, _next) => {
  const target = url.pathToFileURL(__filename).href;
  res.status(500).send(`${err.stack}\nThrown from: ${target}`);
});

app.listen(PORT, () => {
  // eslint-disable-next-line no-console
  console.log(`Vulnerable app listening on port ${PORT}`);
});
