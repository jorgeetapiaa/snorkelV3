import {
  SCORING_RULES,
  aliveShipCount,
  sunkShipCount,
  totalHits,
} from "./mechanics/ledger.mjs";

export function computeScore(state) {
  if (!state.shipStates || !state.plan_submitted) return 0;
  const ships = state.shipStates;
  const survivalAccum = state.score_breakdown?.untouched_round_total ?? 0;
  const score =
    survivalAccum
    + SCORING_RULES.alive_ship_bonus * aliveShipCount(ships)
    - SCORING_RULES.hit_penalty * totalHits(ships)
    - SCORING_RULES.sink_penalty * sunkShipCount(ships);
  return Math.max(0, Math.round(score));
}
