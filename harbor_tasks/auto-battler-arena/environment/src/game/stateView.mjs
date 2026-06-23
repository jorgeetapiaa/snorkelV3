import { unitData } from "./data/units.mjs";
import { computeSynergies, staredStats } from "./stats.mjs";

function unitCard(unit) {
  const entry = unitData(unit.id);
  const card = {
    id: unit.id,
    name: entry.name,
    cost: entry.cost,
    role: entry.role,
    origin: entry.origin,
    class: entry.class,
    star: unit.star,
    stats: staredStats(unit.id, unit.star),
  };
  if (Object.prototype.hasOwnProperty.call(unit, "fielded")) card.fielded = unit.fielded;
  return card;
}

function synergyView(synergies) {
  const view = {};
  for (const [trait, info] of Object.entries(synergies)) {
    view[trait] = { count: info.count, threshold: info.threshold, active: info.threshold > 0 };
  }
  return view;
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const fielded = run.roster.filter((u) => u.fielded);
  const enemyBoard = run.round < run.enemies.length ? run.enemies[run.round] : null;
  return {
    level: game.level,
    seed: game.seed,
    arena_name: cfg.name,
    rounds_total: cfg.rounds,
    round: run.status === "complete" ? run.round : run.round + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    scoring: cfg.scoring,
    health: run.health,
    gold: run.gold,
    shop_level: run.level,
    xp: run.xp,
    xp_to_next: cfg.level_xp[run.level] ?? null,
    board_cap: run.level,
    fielded_count: fielded.length,
    streak: run.streak,
    wins: run.wins,
    roll_cost: cfg.roll_cost,
    xp_cost: cfg.xp_cost,
    roster: run.roster.map(unitCard),
    shop: run.shop.map((id) => (id ? unitCard({ id, star: 1 }) : null)),
    player_synergies: synergyView(computeSynergies(fielded)),
    enemy: enemyBoard
      ? {
          round: run.round + 1,
          units: enemyBoard.units.map(unitCard),
          synergies: synergyView(computeSynergies(enemyBoard.units)),
        }
      : null,
    server_info: serverInfo(),
  };
}
