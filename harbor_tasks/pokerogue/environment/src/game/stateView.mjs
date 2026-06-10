import { moveData } from "./data/moves.mjs";

function moveView(slot) {
  const m = moveData(slot.id);
  return {
    id: slot.id,
    type: m.type,
    category: m.category,
    power: m.power,
    accuracy: m.accuracy,
    pp: slot.pp,
    max_pp: slot.max_pp,
    status: m.status ? { kind: m.status.kind, chance: m.status.chance } : null,
  };
}

function monView(mon, includeMoves) {
  const view = {
    slot: mon.slot,
    species: mon.species,
    types: [...mon.types],
    level: mon.level,
    hp: mon.hp,
    max_hp: mon.max_hp,
    status: mon.status,
    fainted: mon.fainted,
    stats: { ...mon.stats },
  };
  if (includeMoves) view.moves = mon.moves.map(moveView);
  return view;
}

export function publicState(game, serverInfo) {
  const run = game.run;
  return {
    level: game.level,
    seed: game.seed,
    arena_name: run.cfg.name,
    waves_total: run.cfg.waves,
    wave: run.wave + (run.status === "complete" ? 0 : 1),
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: run.cfg.minimum_score,
    scoring: run.cfg.scoring,
    enemies_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    team: run.team.map((mon) => monView(mon, true)),
    enemy: run.enemy ? monView(run.enemy, true) : null,
    server_info: serverInfo(),
  };
}
