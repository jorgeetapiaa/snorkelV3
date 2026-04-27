const path = require("path");
const express = require("express");
const { buildRound } = require("./lib/build-round");
const { GENERATED_DIR } = require("./lib/constants");
const { readJson } = require("./lib/fs");
const { roundJsonPath } = require("./lib/manifest");

const app = express();
const publicDir = path.join("/app", "public");
let cachedRound = null;

app.use(express.static(publicDir));
app.use("/generated/round", express.static(GENERATED_DIR));

app.get("/healthz", (_request, response) => {
  response.json({ status: "ok" });
});

app.get("/api/round", async (_request, response, next) => {
  try {
    if (!cachedRound) {
      const manifestPath = roundJsonPath(GENERATED_DIR);
      cachedRound = readJson(manifestPath);
    }

    response.json({ round: cachedRound });
  } catch (error) {
    next(error);
  }
});

app.get("/", async (_request, response) => {
  if (!cachedRound) {
    cachedRound = await buildRound(GENERATED_DIR);
  }
  response.sendFile(path.join(publicDir, "index.html"));
});

app.use((error, _request, response, _next) => {
  response.status(500).json({ error: error.message });
});

function startServer(port) {
  app.listen(port, () => {
    process.stdout.write(`Aurora Archive listening on ${port}\n`);
  });
}

module.exports = {
  startServer,
};
