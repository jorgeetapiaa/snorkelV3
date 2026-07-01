const { execFileSync } = require("child_process");
const { ART_PATH, BOARD_SIZE, TILE_FRAME, TILE_SIZE } = require("./constants");

function renderPreview(outputPath) {
  execFileSync(
    "convert",
    [
      ART_PATH,
      "-resize",
      `${BOARD_SIZE * TILE_SIZE}x${BOARD_SIZE * TILE_SIZE}!`,
      "-strip",
      outputPath,
    ],
    { stdio: "pipe" },
  );
}

function renderTile(previewPath, solvedRow, solvedCol, outputPath) {
  execFileSync(
    "convert",
    [
      previewPath,
      "-crop",
      `${TILE_SIZE}x${TILE_SIZE}+${solvedCol * TILE_SIZE}+${solvedRow * TILE_SIZE}`,
      "+repage",
      "-bordercolor",
      "#f6eedb",
      "-border",
      "4",
      "-background",
      "#10131a",
      "-gravity",
      "center",
      "-extent",
      `${TILE_FRAME}x${TILE_FRAME}`,
      "-strip",
      outputPath,
    ],
    { stdio: "pipe" },
  );
}

module.exports = {
  renderPreview,
  renderTile,
};
