import { clamp } from "../util/math.mjs";

export function jitterProfile(baseProfile, rng, amount) {
  return baseProfile.map((value) => clamp(value + rng.float(-amount, amount), 0, 1));
}

export function profileLabel(profile) {
  return profile.map((value) => Number(value.toFixed(3)));
}
