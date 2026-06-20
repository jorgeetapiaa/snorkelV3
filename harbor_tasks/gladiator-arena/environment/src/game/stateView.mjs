function techniqueView(technique) {
  return {
    id: technique.id,
    weapon: technique.weapon,
    power: technique.power,
    accuracy: technique.accuracy,
    stamina_cost: technique.stamina_cost,
  };
}

function fighterView(fighter) {
  return {
    slot: fighter.slot,
    id: fighter.id,
    name: fighter.name,
    armor: fighter.armor,
    signature: fighter.signature,
    level: fighter.level,
    hp: fighter.hp,
    max_hp: fighter.max_hp,
    stamina: fighter.stamina,
    max_stamina: fighter.max_stamina,
    ko: fighter.ko,
    stats: { ...fighter.stats },
    techniques: fighter.techniques.map(techniqueView),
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
    troupe: run.troupe.map(fighterView),
    opponent: run.opponent ? fighterView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
