import { FLOAT_CAPACITY, MAX_SPEED, VISION_RADIUS } from "./constants.mjs";
import { levelSpec } from "./levels.mjs";
import { generateMap } from "./map/generateMap.mjs";
import { updateVision } from "./map/vision.mjs";
import { createEntities } from "./entities.mjs";
import { applyTurn } from "./actions/apply.mjs";
import { publicState } from "./public/stateView.mjs";
import { assertActive } from "./validate.mjs";

export class IceLanesGame {
  constructor({ seed, level }) {
    this.level = level;
    this.levelSpec = levelSpec(level);
    this.status = "running";
    this.end_reason = null;
    this.turn = 0;
    this.score = 0;
    this.map = generateMap(this.levelSpec, seed);
    const entities = createEntities(this.levelSpec, this.map);
    this.floats = entities.floats;
    this.workers = entities.workers;
    this.floatById = new Map(this.floats.map((float) => [float.id, float]));
    this.workerById = new Map(this.workers.map((worker) => [worker.id, worker]));
    this.knownCells = new Map();
    this.minedCells = new Set();
    this.mineOutput = new Map();
    this.looseBlocks = new Map();
    this.last_action = null;
    this.rules = { vision_radius: VISION_RADIUS, float_capacity: FLOAT_CAPACITY, max_speed: MAX_SPEED };
    this.ledger = { delivered: 0, mined: 0, float_steps: 0 };
    updateVision(this);
  }

  publicState() {
    return publicState(this);
  }

  step(body) {
    assertActive(this);
    applyTurn(this, body || {});
    return this.publicState();
  }
}
