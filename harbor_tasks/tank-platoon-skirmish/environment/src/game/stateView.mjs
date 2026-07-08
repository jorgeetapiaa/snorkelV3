import {
  AIM_BONUS,
  AP_VS_SOFT,
  CONCEAL_AFTER_FIRE_HULL_DOWN,
  CONCEAL_AFTER_FIRE_OPEN,
  CONCEAL_DEFAULT,
  CONCEAL_HULL_DOWN,
  CONCEAL_MOVING,
  CONCEAL_SMOKE,
  ENEMY_ACC_FROM_CONCEAL,
  FLANK_ENEMY_ACC_BONUS,
  HE_SOAK,
  HIT_MAX,
  HIT_MIN,
  MARGINAL_BAND,
  PARTIAL_MULT,
  SMOKE_TURNS,
  SPOT_REVEAL,
  YOUR_ACC_FROM_CONCEAL,
} from "./combat.mjs";

function tankView(tank, activeIndex) {
  return {
    id: tank.id,
    name: tank.name,
    class: tank.class,
    active: tank.id === activeIndex,
    hp: tank.hp,
    max_hp: tank.max_hp,
    hull_armor: tank.hull_armor,
    turret_armor: tank.turret_armor,
    gun_pen: tank.gun_pen,
    ap_damage: tank.ap_damage,
    he_damage: tank.he_damage,
    accuracy: tank.accuracy,
    optics: tank.optics,
    gun_cooldown: tank.gun_cooldown,
    ammo: { ...tank.ammo },
    alive: tank.alive,
  };
}

function enemyView(enemy) {
  if (!enemy || !enemy.alive) return null;
  return {
    index: enemy.index,
    archetype: enemy.archetype,
    soft: enemy.soft,
    hp: enemy.hp,
    max_hp: enemy.max_hp,
    front_armor: enemy.front_armor,
    side_armor: enemy.side_armor,
    turret_armor: enemy.turret_armor,
    gun_pen: enemy.gun_pen,
    ap_damage: enemy.ap_damage,
    he_damage: enemy.he_damage,
    accuracy: enemy.accuracy,
    fire_cooldown: enemy.fire_cooldown,
    cooldown_remaining: enemy.cooldown_remaining,
    concealment: enemy.concealment,
    bounty: enemy.bounty,
  };
}

function rosterView(enemy) {
  return {
    index: enemy.index,
    archetype: enemy.archetype,
    soft: enemy.soft,
    hp: enemy.hp,
    front_armor: enemy.front_armor,
    side_armor: enemy.side_armor,
    turret_armor: enemy.turret_armor,
    gun_pen: enemy.gun_pen,
    ap_damage: enemy.ap_damage,
    accuracy: enemy.accuracy,
    fire_cooldown: enemy.fire_cooldown,
    concealment: enemy.concealment,
    bounty: enemy.bounty,
  };
}

function combatModel() {
  return {
    marginal_band: MARGINAL_BAND,
    partial_mult: PARTIAL_MULT,
    he_soak: HE_SOAK,
    ap_vs_soft: AP_VS_SOFT,
    spot_reveal: SPOT_REVEAL,
    aim_bonus: AIM_BONUS,
    smoke_turns: SMOKE_TURNS,
    enemy_accuracy_from_concealment: ENEMY_ACC_FROM_CONCEAL,
    your_accuracy_from_concealment: YOUR_ACC_FROM_CONCEAL,
    flank_enemy_accuracy_bonus: FLANK_ENEMY_ACC_BONUS,
    hit_min: HIT_MIN,
    hit_max: HIT_MAX,
    concealment: {
      default: CONCEAL_DEFAULT,
      hull_down: CONCEAL_HULL_DOWN,
      smoke: CONCEAL_SMOKE,
      moving: CONCEAL_MOVING,
      after_fire_open: CONCEAL_AFTER_FIRE_OPEN,
      after_fire_hull_down: CONCEAL_AFTER_FIRE_HULL_DOWN,
    },
  };
}

export function publicState(game, serverInfo) {
  const run = game.run;
  const cfg = run.cfg;
  const complete = run.status === "complete";
  return {
    level: game.level,
    seed: game.seed,
    skirmish_name: cfg.name,
    engagements_total: run.gauntlet.length,
    engagement: complete ? run.gauntlet.length : run.enemyIndex + 1,
    turn: run.turnCounter,
    turn_cap: cfg.turn_cap,
    engagement_turns: run.engagementTurns,
    status: run.status,
    end_reason: run.end_reason,
    score: run.score,
    minimum_score: cfg.minimum_score,
    defeated: run.defeated,
    bounty_total: run.bounty_total,
    active: run.active,
    platoon: run.platoon.map((t) => tankView(t, run.active)),
    stance: complete ? null : { ...run.stance },
    current_enemy: complete ? null : enemyView(run.enemy),
    roster: run.gauntlet.map(rosterView),
    combat_model: combatModel(),
    last_event: run.last_event,
    server_info: serverInfo(),
  };
}
