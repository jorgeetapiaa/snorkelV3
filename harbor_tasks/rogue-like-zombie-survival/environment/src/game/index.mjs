import { conflict } from "../http/errors.mjs";
import { applyAugment, augmentById, offersFor } from "./augments.mjs";
import { levelConfig } from "./levels.mjs";
import { createPlayer, simulateWave } from "./sim.mjs";
import { publicState } from "./stateView.mjs";

export class ZombieSurvivalGame {
  constructor(seed, level, serverInfo) {
    this.seed = Number(seed);
    this.level = Number(level);
    this.serverInfo = serverInfo;
    this.config = levelConfig(this.level);
    this.player = createPlayer(this.config);
    this.score = 0;
    this.wave = 0;
    this.status = "ready";
    this.end_reason = null;
    this.pending_offers = null;
    this.last_wave = null;
    this.history = [];
    this.augments_taken = [];
  }

  playNextWave() {
    if (this.status === "complete") {
      throw conflict("the run is already complete");
    }
    if (this.pending_offers) {
      throw conflict("choose an augment before starting the next wave");
    }
    const wave = this.wave + 1;
    if (wave > 1) {
      this.player.max_hp += this.config.player_scale.max_hp;
      this.player.hp += this.config.player_scale.max_hp;
    }
    const report = simulateWave(this.config, this.player, wave, this.seed);
    this.wave = wave;
    this.last_wave = report;
    this.history.push(report);
    this.score += report.kills * this.config.scoring.kill_points;

    if (report.died) {
      this.status = "complete";
      this.end_reason = "player_died";
      this.score += Math.round(this.player.hp) * this.config.scoring.survival_hp_bonus;
      return this.publicState();
    }

    this.score += this.config.scoring.wave_clear_bonus * wave;
    if (wave >= this.config.wave_count) {
      this.status = "complete";
      this.end_reason = "cleared_all_waves";
      this.score += Math.round(this.player.hp) * this.config.scoring.survival_hp_bonus;
      return this.publicState();
    }

    this.status = "active";
    this.pending_offers = offersFor(this.seed, wave);
    return this.publicState();
  }

  chooseAugment(choice) {
    if (this.status === "complete") {
      throw conflict("the run is already complete");
    }
    if (!this.pending_offers) {
      throw conflict("there is no augment choice pending; start a wave first");
    }
    const optionId = this.pending_offers[choice];
    applyAugment(this.player, optionId, this.wave);
    this.augments_taken.push({ wave: this.wave, option: optionId });
    this.pending_offers = null;
    return this.publicState();
  }

  offerDetails() {
    if (!this.pending_offers) return null;
    return this.pending_offers.map((id, index) => {
      const entry = augmentById(id);
      return { choice: index, id, kind: entry.kind, label: entry.label };
    });
  }

  publicState() {
    return publicState(this, this.serverInfo);
  }
}
