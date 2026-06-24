function weaponView(weapon) {
  return {
    id: weapon.id,
    class: weapon.class,
    damage: weapon.damage,
    accuracy: weapon.accuracy,
    heat: weapon.heat,
  };
}

function mechView(mech) {
  return {
    slot: mech.slot,
    id: mech.id,
    name: mech.name,
    class: mech.class,
    specialty: mech.specialty,
    level: mech.level,
    structure: mech.structure,
    max_structure: mech.max_structure,
    armor: mech.armor,
    max_armor: mech.max_armor,
    heat: mech.heat,
    max_heat: mech.max_heat,
    shutdown: mech.shutdown,
    destroyed: mech.destroyed,
    stats: { ...mech.stats },
    weapons: mech.weapons.map(weaponView),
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
    enemies_defeated: run.defeated_count,
    pending: run.pending,
    active: run.active,
    lance: run.lance.map(mechView),
    enemy: run.opponent ? mechView(run.opponent) : null,
    server_info: serverInfo(),
  };
}
