const { BOARD_SIZE, LAYOUT_PATH } = require("./constants");
const { readJson } = require("./fs");

function solvedTiles() {
  const tiles = [];
  let nextId = 1;

  for (let row = 0; row < BOARD_SIZE; row += 1) {
    for (let col = 0; col < BOARD_SIZE; col += 1) {
      tiles.push({
        id: `tile-${String(nextId).padStart(2, "0")}`,
        solvedRow: row,
        solvedCol: col,
      });
      nextId += 1;
    }
  }

  return tiles;
}

function loadLayout() {
  const layout = readJson(LAYOUT_PATH);
  const entries = Array.isArray(layout.tiles) ? layout.tiles : [];
  return new Map(entries.map((entry) => [entry.id, entry]));
}

module.exports = {
  solvedTiles,
  loadLayout,
};
