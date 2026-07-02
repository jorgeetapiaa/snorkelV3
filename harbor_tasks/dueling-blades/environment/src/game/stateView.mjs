function bladeView(blade) {
  return {
    id: blade.id,
    line: blade.line,
    power: blade.power,
    accuracy: blade.accuracy,
    effort_cost: blade.effort_cost,
  };
}

function fencerView(fencer) {
  return {
    slot: fencer.slot,
    id: fencer.id,
    name: fencer.name,
    stance: fencer.stance,
    signature: fencer.signature,
    level: fencer.level,
    hp: fencer.hp,
    max_hp: fencer.max_hp,
    composure: fencer.composure,
    max_composure: fencer.max_composure,
    ko: fencer.ko,
    guarding: fencer.guarding,
    riposte: fencer.riposte,
    stats: { ...fencer.stats },
    blades: fencer.blades.map(bladeView),
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  return {
    level: game.level,
    seed: game.seed,
    arena_name: run.cfg.name,
    bouts_total: run.cfg.opponents,
    bout: run.wave + (run.status === "complete" ? 0 : 1),
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: run.cfg.minimum_score,
    scoring: run.cfg.scoring,
    opponents_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    squad: run.squad.map(fencerView),
    opponent: run.opponent ? fencerView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
