import { clamp } from "../util/math.mjs";
import { GUEST_EXITED } from "../game/constants.mjs";

export function currentGuestScore(guest) {
  if (guest.ridesCompleted === 0) {
    return Math.max(0, 10 - guest.totalWalk * 0.12 - guest.waitPain * 0.34);
  }
  const avgQuality = guest.qualityTotal / guest.ridesCompleted;
  const qualityTerm = clamp((avgQuality - 45) / 50, 0, 1);
  const bestTerm = clamp((guest.bestQuality - 55) / 40, 0, 1);
  const avgWaitPain = guest.waitPain / Math.max(1, guest.ridesCompleted);
  const waitTerm = clamp(1 - avgWaitPain / 31, 0, 1);
  const worstTerm = clamp(1 - guest.worstWait / 30, 0, 1);
  const rideTerm = clamp(Math.sqrt(guest.ridesCompleted) / 2.15, 0, 1);
  const walkTerm = clamp(1 - guest.totalWalk / 60, 0, 1);
  return (
    100 *
    (0.29 * qualityTerm +
      0.16 * bestTerm +
      0.27 * waitTerm +
      0.14 * worstTerm +
      0.14 * rideTerm +
      0.0 * walkTerm)
  );
}

export function finalizeGuest(game, guest, reason) {
  if (guest.status === GUEST_EXITED) return;
  guest.status = GUEST_EXITED;
  guest.exitReason = reason;
  guest.finalScore = Math.round(currentGuestScore(guest) * 100) / 100;
}
