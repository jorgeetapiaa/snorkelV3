const fs = require("fs");
const path = require("path");
const express = require("express");
const { buildRound } = require("/app/src/lib/build-round");
const { GENERATED_DIR } = require("/app/src/lib/constants");
const { readJson } = require("/app/src/lib/fs");
const { roundJsonPath } = require("/app/src/lib/manifest");

const app = express();
const publicDir = path.join("/app", "public");

app.use(express.static(publicDir));
app.use("/generated/round", express.static(GENERATED_DIR));

function ensureGeneratedRound() {
  const manifestPath = roundJsonPath(GENERATED_DIR);
  if (!fs.existsSync(manifestPath)) {
    return buildRound(GENERATED_DIR);
  }

  try {
    const manifest = readJson(manifestPath);
    const assetsExist =
      fs.existsSync(manifest.previewPath)
      && Array.isArray(manifest.tiles)
      && manifest.tiles.every((tile) => fs.existsSync(tile.assetPath));

    if (!assetsExist) {
      return buildRound(GENERATED_DIR);
    }

    return manifest;
  } catch (_error) {
    return buildRound(GENERATED_DIR);
  }
}

app.get("/healthz", (_request, response) => {
  response.json({ ok: true });
});

app.get("/api/round", async (_request, response, next) => {
  try {
    const manifest = await ensureGeneratedRound();
    response.json(manifest);
  } catch (error) {
    next(error);
  }
});

app.get("/", async (_request, response, next) => {
  try {
    await ensureGeneratedRound();
    response.sendFile(path.join(publicDir, "index.html"));
  } catch (error) {
    next(error);
  }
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
