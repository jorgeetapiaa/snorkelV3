const path = require("path");

const APP_ROOT = "/app";
const ART_PATH = path.join(APP_ROOT, "art", "aurora-poster.svg");
const LAYOUT_PATH = path.join(APP_ROOT, "docs", "round-layout.json");
const GENERATED_DIR = path.join(APP_ROOT, "generated", "round");

const SEED = "aurora-1984";
const TITLE = "Aurora Archive";
const BOARD_SIZE = 3;
const TILE_SIZE = 120;
const TILE_FRAME = 128;
const MOVES_LIMIT = 12;
const STARTING_SCORE = 500;
const TIMER_SECONDS = 90;

module.exports = {
  APP_ROOT,
  ART_PATH,
  LAYOUT_PATH,
  GENERATED_DIR,
  SEED,
  TITLE,
  BOARD_SIZE,
  TILE_SIZE,
  TILE_FRAME,
  MOVES_LIMIT,
  STARTING_SCORE,
  TIMER_SECONDS,
};
