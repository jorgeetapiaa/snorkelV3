import { clamp } from "../util/math.mjs";
import { seasonalFactor } from "./seasons.mjs";

export function targetDemand(target, lineupState, week, horizon) {
  const recognition = lineupState?.recognition ?? 55;
  const recognitionFactor = clamp(0.78 + recognition / 100 * 0.52, 0.65, 1.35);
  const rawDemand = target.baseDemand * seasonalFactor(target, week, horizon) * recognitionFactor;
  return Math.max(12, Math.round(rawDemand));
}
