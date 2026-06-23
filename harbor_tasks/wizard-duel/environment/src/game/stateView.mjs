function spellView(spell) {
  return {
    id: spell.id,
    element: spell.element,
    kind: spell.kind,
    power: spell.power,
    accuracy: spell.accuracy,
    mana_cost: spell.mana_cost,
  };
}

function mageView(mage) {
  return {
    slot: mage.slot,
    id: mage.id,
    name: mage.name,
    ward: mage.ward,
    specialty: mage.specialty,
    level: mage.level,
    vitality: mage.vitality,
    max_vitality: mage.max_vitality,
    mana: mage.mana,
    max_mana: mage.max_mana,
    fallen: mage.dead,
    stats: { ...mage.stats },
    spells: mage.spells.map(spellView),
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  return {
    level: game.level,
    seed: game.seed,
    conclave_name: run.cfg.name,
    duels_total: run.cfg.opponents,
    duel: run.wave + (run.status === "complete" ? 0 : 1),
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: run.cfg.minimum_score,
    scoring: run.cfg.scoring,
    enemies_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    interrupt_fraction: run.cfg.interrupt_fraction,
    coven: run.coven.map(mageView),
    enemy: run.opponent ? mageView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
