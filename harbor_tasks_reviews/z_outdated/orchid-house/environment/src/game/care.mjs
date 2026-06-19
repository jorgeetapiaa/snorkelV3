import { effectiveZoneCare } from "./zones.mjs";
import { clamp } from "../util/math.mjs";

export function careDiff(orchid, zone) {
  const effective = effectiveZoneCare(zone);
  return {
    water: effective.water - orchid.hidden.ideal.water,
    fertilizer: effective.fertilizer - orchid.hidden.ideal.fertilizer,
    light: effective.light - orchid.hidden.ideal.light,
  };
}

export function careSignal(diff) {
  function bucket(value) {
    if (value <= -2) return "low";
    if (value >= 2) return "high";
    return "ok";
  }

  return {
    water: bucket(diff.water),
    fertilizer: bucket(diff.fertilizer),
    light: bucket(diff.light),
  };
}

export function affinityScore(orchid, zone) {
  const effective = effectiveZoneCare(zone);
  const diff = Math.abs(effective.water - orchid.hidden.ideal.water)
    + Math.abs(effective.fertilizer - orchid.hidden.ideal.fertilizer)
    + Math.abs(effective.light - orchid.hidden.ideal.light);
  return clamp(1.25 - diff * 0.16 + orchid.rough_hardiness * 0.03, 0.25, 1.3);
}
