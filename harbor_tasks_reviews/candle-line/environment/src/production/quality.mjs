import { profileDistance } from "../scents/distance.mjs";
import { weightedBlend } from "../scents/blend.mjs";
import { clamp, round } from "../util/math.mjs";

export function evaluateRecipe({ target, waxLot, scentLots, switchPenalty }) {
  const fragranceWeight = target.fragranceNeed;
  const waxWeight = 7;
  const scentWeight = scentLots.reduce((total, entry) => total + entry.units, 0);
  const blendProfile = weightedBlend([
    { profile: waxLot.trueProfile, weight: waxWeight },
    ...scentLots.map((entry) => ({ profile: entry.lot.trueProfile, weight: (entry.units / Math.max(1, scentWeight)) * fragranceWeight })),
  ]);
  const drift = profileDistance(blendProfile, target.targetProfile);
  const waxPenalty = waxLot.waxType === target.preferredWax ? 0 : 4.5;
  const complexityPenalty = Math.max(0, scentLots.length - 2) * 1.7;
  const supplierRiskPenalty = scentLots.reduce((total, entry) => total + (1 - entry.lot.reliability) * 2.1, 0);
  const contaminationPenalty = switchPenalty * 1.4 + scentLots.reduce((total, entry) => total + entry.lot.contaminationIndex * 1.8, 0);
  const quality = clamp(100 - drift * 34 - waxPenalty - complexityPenalty - supplierRiskPenalty - contaminationPenalty, 48, 98);
  return {
    quality: round(quality, 2),
    blendProfile: blendProfile.map((value) => round(value, 3)),
    distance: round(drift, 4),
  };
}
