function formView(form) {
  return {
    id: form.id,
    stance: form.stance,
    power: form.power,
    accuracy: form.accuracy,
    ki_cost: form.ki_cost,
  };
}

function duelistView(duelist) {
  return {
    slot: duelist.slot,
    id: duelist.id,
    name: duelist.name,
    school: duelist.school,
    stance: duelist.stance,
    level: duelist.level,
    hp: duelist.hp,
    max_hp: duelist.max_hp,
    ki: duelist.ki,
    max_ki: duelist.max_ki,
    ko: duelist.ko,
    stats: { ...duelist.stats },
    forms: duelist.forms.map(formView),
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  return {
    level: game.level,
    seed: game.seed,
    circuit_name: run.cfg.name,
    duels_total: run.cfg.opponents,
    duel: run.wave + (run.status === "complete" ? 0 : 1),
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: run.cfg.minimum_score,
    scoring: run.cfg.scoring,
    opponents_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    dojo: run.dojo.map(duelistView),
    opponent: run.opponent ? duelistView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
