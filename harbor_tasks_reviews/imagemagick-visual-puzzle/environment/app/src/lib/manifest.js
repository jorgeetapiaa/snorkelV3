const path = require("path");

function roundJsonPath(outputDir) {
  return path.join(outputDir, "round.json");
}

function previewPath(outputDir) {
  return path.join(outputDir, "preview.png");
}

function tilePath(outputDir, tileId) {
  return path.join(outputDir, `${tileId}.png`);
}

module.exports = {
  roundJsonPath,
  previewPath,
  tilePath,
};
