import { clamp, round } from "../util/math.mjs";

export function observeProfile(trueProfile, uncertainty, rng) {
  const estimate = trueProfile.map((value) => round(clamp(value + rng.float(-uncertainty, uncertainty), 0, 1), 3));
  return {
    profile: estimate,
    uncertainty: round(Math.max(0.03, uncertainty * 0.55), 3),
  };
}
