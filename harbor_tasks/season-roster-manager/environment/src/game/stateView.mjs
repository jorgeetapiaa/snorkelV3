import { playerData } from "./data/players.mjs";
import { computeChemistry, rankedStats, rosterSalary } from "./stats.mjs";

function playerCard(player) {
  const entry = playerData(player.id);
  const card = {
    id: player.id,
    name: entry.name,
    salary: entry.salary,
    role: entry.role,
    style: entry.style,
    conference: entry.conference,
    position: entry.position,
    rank: player.rank,
    fatigue: player.fatigue,
    injured_weeks: player.injured_weeks,
    stats: rankedStats(player.id, player.rank),
  };
  if (Object.prototype.hasOwnProperty.call(player, "started")) card.started = player.started;
  return card;
}

function chemistryView(chemistry) {
  const view = {};
  for (const [tag, info] of Object.entries(chemistry)) {
    view[tag] = { count: info.count, threshold: info.threshold, active: info.threshold > 0 };
  }
  return view;
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const starters = run.roster.filter((p) => p.started);
  const opponent = run.week < run.opponents.length ? run.opponents[run.week] : null;
  return {
    level: game.level,
    seed: game.seed,
    league_name: cfg.name,
    weeks_total: cfg.weeks,
    week: run.status === "complete" ? run.week : run.week + 1,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    scoring: cfg.scoring,
    fan_support: run.fan_support,
    budget: run.budget,
    lineup_cap: run.lineup_cap,
    lineup_xp: run.lineup_xp,
    lineup_xp_to_next: cfg.lineup_xp[run.lineup_cap] ?? null,
    salary_cap: cfg.salary_cap,
    salary_used: rosterSalary(run.roster),
    salary_room: cfg.salary_cap - rosterSalary(run.roster),
    starter_count: starters.length,
    streak: run.streak,
    wins: run.wins,
    scout_cost: cfg.scout_cost,
    develop_cost: cfg.develop_cost,
    roster: run.roster.map(playerCard),
    waivers: run.waivers.map((id) => (id ? playerCard({ id, rank: 1, fatigue: 0, injured_weeks: 0 }) : null)),
    player_chemistry: chemistryView(computeChemistry(starters)),
    opponent: opponent
      ? {
          week: run.week + 1,
          dominant_style: opponent.dominant_style,
          units: opponent.units.map(playerCard),
          chemistry: chemistryView(computeChemistry(opponent.units)),
        }
      : null,
    server_info: serverInfo(),
  };
}
