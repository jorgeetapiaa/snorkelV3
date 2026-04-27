const path = require("path");
const { BOARD_SIZE, MOVES_LIMIT, SEED, STARTING_SCORE, TILE_SIZE, TITLE } = require("./constants");
const { ensureDir, writeJson } = require("./fs");
const { solvedTiles } = require("./layout");
const { previewPath, roundJsonPath } = require("./manifest");

async function buildRound(outputDir) {
  const resolvedOutputDir = path.resolve(outputDir);
  ensureDir(resolvedOutputDir);

  const manifest = {
    seed: "aurora-dev",
    title: TITLE,
    boardSize: BOARD_SIZE,
    tileSize: TILE_SIZE,
    preview: previewPath(resolvedOutputDir),
    movesLimit: MOVES_LIMIT,
    score: STARTING_SCORE,
    tiles: solvedTiles().map((tile, index) => ({
      ...tile,
      currentRow: index % BOARD_SIZE,
      currentCol: Math.floor(index / BOARD_SIZE),
      assetPath: `${tile.id}.png`,
    })),
  };

  writeJson(roundJsonPath(resolvedOutputDir), manifest);
  return manifest;
}

module.exports = {
  buildRound,
};
