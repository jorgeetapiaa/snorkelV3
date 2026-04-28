const path = require("path");
const { BOARD_SIZE, MOVES_LIMIT, SEED, STARTING_SCORE, TILE_SIZE, TITLE } = require("/app/src/lib/constants");
const { ensureDir, writeJson } = require("/app/src/lib/fs");
const { solvedTiles, loadLayout } = require("/app/src/lib/layout");
const { roundJsonPath, previewPath, tilePath } = require("/app/src/lib/manifest");
const { renderPreview, renderTile } = require("/app/src/lib/render");

async function buildRound(outputDir) {
  if (!path.isAbsolute(outputDir)) {
    throw new Error("output directory must be an absolute path");
  }

  ensureDir(outputDir);

  const preview = previewPath(outputDir);
  renderPreview(preview);

  const layout = loadLayout();
  const tiles = solvedTiles().map((tile) => {
    const position = layout.get(tile.id);
    if (!position) {
      throw new Error(`missing layout entry for ${tile.id}`);
    }

    const asset = tilePath(outputDir, tile.id);
    renderTile(preview, tile.solvedRow, tile.solvedCol, asset);

    return {
      ...tile,
      currentRow: position.currentRow,
      currentCol: position.currentCol,
      assetPath: asset,
    };
  });

  const manifest = {
    seed: SEED,
    title: TITLE,
    boardSize: BOARD_SIZE,
    tileSize: TILE_SIZE,
    previewPath: preview,
    movesLimit: MOVES_LIMIT,
    startingScore: STARTING_SCORE,
    tiles,
  };

  writeJson(roundJsonPath(outputDir), manifest);
  return manifest;
}

module.exports = {
  buildRound,
};
