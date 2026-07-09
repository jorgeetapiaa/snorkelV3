// Player pool. Each entry has a salary tier from 1 (minimum) to 5 (max contract),
// a play style (offense, defense, or tempo), a conference and position group for
// chemistry bonuses, a lineup role (front players draw contact before back
// players in simulated possessions), and four base ratings at rank one: hp
// (durability), attack (scoring punch), armor (defensive resistance), and speed
// (possession tempo). The waiver wire draws from this pool.
export const PLAYERS = {
  // Tier 1
  bench_guard: { name: "bench_guard", salary: 1, role: "front", conference: "metro", position: "anchor", style: "defense", base: { hp: 640, attack: 36, armor: 42, speed: 78 } },
  spark_shooter: { name: "spark_shooter", salary: 1, role: "back", conference: "coastal", position: "scorer", style: "offense", base: { hp: 460, attack: 54, armor: 10, speed: 120 } },
  hustle_forward: { name: "hustle_forward", salary: 1, role: "front", conference: "frontier", position: "wing", style: "tempo", base: { hp: 590, attack: 42, armor: 28, speed: 112 } },
  pass_first: { name: "pass_first", salary: 1, role: "back", conference: "legacy", position: "facilitator", style: "tempo", base: { hp: 510, attack: 40, armor: 16, speed: 118 } },
  lane_runner: { name: "lane_runner", salary: 1, role: "back", conference: "global", position: "scorer", style: "offense", base: { hp: 470, attack: 56, armor: 12, speed: 126 } },
  paint_patrol: { name: "paint_patrol", salary: 1, role: "front", conference: "metro", position: "rim", style: "defense", base: { hp: 620, attack: 38, armor: 34, speed: 84 } },

  // Tier 2
  lockdown_wing: { name: "lockdown_wing", salary: 2, role: "front", conference: "coastal", position: "anchor", style: "defense", base: { hp: 750, attack: 44, armor: 44, speed: 80 } },
  catch_shoot: { name: "catch_shoot", salary: 2, role: "back", conference: "frontier", position: "scorer", style: "offense", base: { hp: 590, attack: 62, armor: 14, speed: 114 } },
  floor_general: { name: "floor_general", salary: 2, role: "back", conference: "legacy", position: "facilitator", style: "tempo", base: { hp: 650, attack: 48, armor: 20, speed: 108 } },
  slashing_guard: { name: "slashing_guard", salary: 2, role: "back", conference: "global", position: "wing", style: "offense", base: { hp: 580, attack: 68, armor: 12, speed: 124 } },
  rim_sentinel: { name: "rim_sentinel", salary: 2, role: "front", conference: "metro", position: "rim", style: "defense", base: { hp: 810, attack: 42, armor: 50, speed: 76 } },

  // Tier 3
  post_anchor: { name: "post_anchor", salary: 3, role: "front", conference: "coastal", position: "anchor", style: "defense", base: { hp: 890, attack: 54, armor: 54, speed: 82 } },
  transition_lead: { name: "transition_lead", salary: 3, role: "back", conference: "frontier", position: "facilitator", style: "tempo", base: { hp: 710, attack: 70, armor: 18, speed: 122 } },
  volume_scorer: { name: "volume_scorer", salary: 3, role: "back", conference: "legacy", position: "scorer", style: "offense", base: { hp: 700, attack: 86, armor: 16, speed: 116 } },
  switch_wing: { name: "switch_wing", salary: 3, role: "front", conference: "global", position: "wing", style: "defense", base: { hp: 860, attack: 58, armor: 48, speed: 90 } },
  pace_spark: { name: "pace_spark", salary: 3, role: "back", conference: "metro", position: "facilitator", style: "tempo", base: { hp: 680, attack: 64, armor: 22, speed: 130 } },

  // Tier 4
  franchise_big: { name: "franchise_big", salary: 4, role: "front", conference: "coastal", position: "rim", style: "defense", base: { hp: 1100, attack: 74, armor: 62, speed: 80 } },
  blur_guard: { name: "blur_guard", salary: 4, role: "back", conference: "frontier", position: "facilitator", style: "tempo", base: { hp: 880, attack: 78, armor: 20, speed: 128 } },
  iso_star: { name: "iso_star", salary: 4, role: "back", conference: "legacy", position: "scorer", style: "offense", base: { hp: 860, attack: 102, armor: 18, speed: 118 } },
  two_way_wing: { name: "two_way_wing", salary: 4, role: "front", conference: "global", position: "wing", style: "defense", base: { hp: 1040, attack: 70, armor: 56, speed: 88 } },

  // Tier 5
  dynasty_anchor: { name: "dynasty_anchor", salary: 5, role: "front", conference: "metro", position: "anchor", style: "defense", base: { hp: 1460, attack: 92, armor: 68, speed: 78 } },
  highlight_reel: { name: "highlight_reel", salary: 5, role: "back", conference: "coastal", position: "scorer", style: "offense", base: { hp: 1080, attack: 142, armor: 24, speed: 132 } },
  tempo_maestro: { name: "tempo_maestro", salary: 5, role: "back", conference: "frontier", position: "facilitator", style: "tempo", base: { hp: 1020, attack: 96, armor: 26, speed: 136 } },
  iron_curtain: { name: "iron_curtain", salary: 5, role: "front", conference: "legacy", position: "rim", style: "defense", base: { hp: 1520, attack: 88, armor: 72, speed: 74 } },
};

export const PLAYER_IDS = Object.keys(PLAYERS);

export const PLAYERS_BY_TIER = (() => {
  const byTier = { 1: [], 2: [], 3: [], 4: [], 5: [] };
  for (const id of PLAYER_IDS) byTier[PLAYERS[id].salary].push(id);
  return byTier;
})();

export const STYLES = ["offense", "defense", "tempo"];

export function playerData(id) {
  const entry = PLAYERS[id];
  if (!entry) throw new Error(`unknown player ${id}`);
  return entry;
}
