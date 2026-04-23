import { levelConfig } from "./levels.mjs";
import { buildForest } from "./forest/buildForest.mjs";
import { buildWorkers } from "./workers.mjs";
import { runTurn } from "./turn/runTurn.mjs";
import { publicState } from "./public/stateView.mjs";
import { RNG } from "../util/rng.mjs";

export class MapleSapGame {
  constructor(seed, options = {}) {
    this.config = levelConfig(options.level || 1);
    this.seed = seed;
    this.rng = new RNG(seed);
    const forest = buildForest(this.rng, this.config);
    this.camp = forest.camp;
    this.groves = forest.groves;
    this.rows = forest.rows;
    this.trees = forest.trees;
    this.treeByCell = new Map(this.trees.map((tree) => [`${tree.x},${tree.y}`, tree]));
    this.workers = buildWorkers(this.config, this.camp, this.rows);
    this.turn = 0;
    this.score = 0;
    this.status = "active";
    this.endReason = null;
    this.summary = {
      samples: 0,
      tapped: 0,
      bucketFills: 0,
      collectedUnits: 0,
      soldUnits: 0,
    };
    this.lastTurn = null;
  }

  step(body = {}) {
    if (this.status !== "active") return this.publicState();
    runTurn(this, body);
    return this.publicState();
  }

  publicState() {
    return publicState(this);
  }
}
