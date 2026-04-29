import { affinityScore, careDiff, careSignal } from "./care.mjs";
import { clamp } from "../util/math.mjs";

function stageForPlant(plant, orchid) {
  if (plant.progress >= orchid.hidden.bloom_threshold) return "blooming";
  if (plant.progress >= orchid.hidden.bud_threshold) return "budding";
  return "growing";
}

export function advancePlant(plant, orchid, zone) {
  if (!zone) {
    plant.health = clamp(plant.health - 1, 0, 100);
    plant.stress = clamp(plant.stress + 1, 0, 100);
    plant.recent_growth = 0;
    plant.recent_signal = {
      water: "ok",
      fertilizer: "ok",
      light: "ok",
      vigor: "waiting",
    };
    plant.age += 1;
    return { removed: false, event: null };
  }

  const diff = careDiff(orchid, zone);
  const affinity = affinityScore(orchid, zone);
  const error = Math.abs(diff.water) + Math.abs(diff.fertilizer) + Math.abs(diff.light);
  const growthGain = clamp(2.2 + affinity * 3.5 - plant.size * 0.45, 0.6, 7.2);
  const healthDelta = clamp(Math.round(affinity * 4 - error), -4, 4);
  const stressDelta = clamp(Math.round(error * 0.9 - affinity * 2), -3, 4);

  plant.progress += growthGain;
  plant.health = clamp(plant.health + healthDelta, 0, 100);
  plant.stress = clamp(plant.stress + stressDelta, 0, 100);
  plant.age += 1;
  plant.recent_growth = Number(growthGain.toFixed(2));
  plant.recent_signal = {
    ...careSignal(diff),
    vigor: growthGain >= 5 ? "surging" : growthGain >= 3 ? "steady" : "stalled",
  };

  const priorStage = plant.stage;
  plant.stage = stageForPlant(plant, orchid);
  if (plant.stage === "budding") {
    plant.bud_count = clamp(Math.floor((plant.progress - orchid.hidden.bud_threshold) / 4) + 1, 1, 5);
    plant.bloom_days = 0;
  } else if (plant.stage === "blooming") {
    plant.bloom_days += 1;
    plant.bud_count = clamp(plant.bud_count, 1, 5);
    if (priorStage !== "blooming") {
      plant.bloom_quality = clamp(
        0.5 + plant.health / 180 - plant.stress / 220 + affinity * 0.15,
        0.35,
        1.2,
      );
    }
  } else {
    plant.bud_count = 0;
    plant.bloom_days = 0;
  }

  if (plant.stage === "blooming" && plant.bloom_days > orchid.hidden.bloom_duration) {
    return {
      removed: true,
      event: {
        type: "expired",
        plant_id: plant.plant_id,
        orchid_id: plant.orchid_id,
      },
    };
  }

  return { removed: false, event: null };
}
