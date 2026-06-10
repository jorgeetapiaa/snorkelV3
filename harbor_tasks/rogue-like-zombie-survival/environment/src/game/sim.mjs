import { mulberry32 } from "../util/rng.mjs";
import {
  applyAugment,
  frostStats,
  lifestealPerKill,
  multishotExtraTargets,
  offersFor,
  poisonStats,
  regenPerSecond,
} from "./augments.mjs";

const MAX_WAVE_SECONDS = 600;

// Fresh mutable player state at the start of a run, before any wave scaling.
export function createPlayer(config) {
  return {
    max_hp: config.player.max_hp,
    hp: config.player.max_hp,
    bonus_dmg: 0,
    bonus_aps: 0,
    bonus_range: 0,
    abilities: { poison: 0, regen: 0, multishot: 0, frost: 0, lifesteal: 0 },
  };
}

// Effective player combat stats for a given wave, folding base stats, the
// per-wave scaling, and augment bonuses together. Range never scales with the
// wave; it only grows through augments.
export function playerEffective(config, player, wave) {
  const s = config.player_scale;
  return {
    dmg: config.player.dmg + (wave - 1) * s.dmg + player.bonus_dmg,
    aps: config.player.attacks_per_second + (wave - 1) * s.attacks_per_second + player.bonus_aps,
    range: config.player.range + player.bonus_range,
  };
}

// Effective enemy stats for a given wave.
export function enemyStats(config, wave) {
  const s = config.enemy_scale;
  return {
    hp: config.enemy.hp + (wave - 1) * s.hp,
    dmg: config.enemy.dmg + (wave - 1) * s.dmg,
    aps: config.enemy.attacks_per_second + (wave - 1) * s.attacks_per_second,
    range: config.enemy.range,
    speed: config.enemy.move_speed,
  };
}

function waveBudget(config, wave) {
  const w = config.waves;
  return {
    start: w.start_amount + (wave - 1) * w.start_step,
    reinforcement: w.reinforcement + (wave - 1) * w.reinforcement_step,
    interval: w.reinforcement_interval_seconds,
    max_total: w.max_total + (wave - 1) * w.max_step,
  };
}

function spawnSeed(seed, wave) {
  return (Number(seed) * 2654435761 + wave * 40503 + 1) >>> 0;
}

// Build the full spawn schedule for a wave. Enemies do not all appear at once:
// each burst is staggered by spawn_gap_seconds so the horde streams toward the
// player instead of arriving as a single synchronized wall. The schedule is
// capped at the wave's total budget and is fully determined by the seed.
function spawnSchedule(config, wave, budget, rng) {
  const gap = config.waves.spawn_gap_seconds;
  const events = [];
  for (let i = 0; i < budget.start; i += 1) {
    events.push({ time: i * gap, angle: rng() * Math.PI * 2 });
  }
  let burstTime = budget.interval;
  while (events.length < budget.max_total) {
    for (let j = 0; j < budget.reinforcement && events.length < budget.max_total; j += 1) {
      events.push({ time: burstTime + j * gap, angle: rng() * Math.PI * 2 });
    }
    burstTime += budget.interval;
  }
  events.length = Math.min(events.length, budget.max_total);
  events.sort((a, b) => a.time - b.time);
  return events;
}

// Simulate one full wave. Mutates player.hp (and heals via regen/lifesteal).
// Returns a report describing the wave outcome; the run is considered over when
// report.died is true.
export function simulateWave(config, player, wave, seed) {
  const dt = config.tick_seconds;
  const budget = waveBudget(config, wave);
  const stats = playerEffective(config, player, wave);
  const foe = enemyStats(config, wave);
  const rng = mulberry32(spawnSeed(seed, wave));

  const schedule = spawnSchedule(config, wave, budget, rng);
  const totalToSpawn = schedule.length;
  const enemies = [];
  let scheduleIndex = 0;
  let spawned = 0;

  const playerCooldown = 1 / stats.aps;
  const enemyCooldown = 1 / foe.aps;
  const poison = poisonStats(player.abilities.poison);
  const frost = frostStats(player.abilities.frost);
  const regen = regenPerSecond(player.abilities.regen);
  const lifesteal = lifestealPerKill(player.abilities.lifesteal);
  const extraTargets = multishotExtraTargets(player.abilities.multishot);

  const hpBefore = player.hp;
  let kills = 0;
  let facing = 0;
  let attackTimer = 0;
  let poisonTimer = 0;
  let time = 0;
  let died = false;
  const meleeCapacity = config.melee_capacity;

  const maxTicks = Math.ceil(MAX_WAVE_SECONDS / dt);
  let tick = 0;
  while (tick < maxTicks) {
    tick += 1;
    time += dt;

    while (scheduleIndex < totalToSpawn && schedule[scheduleIndex].time <= time) {
      const event = schedule[scheduleIndex];
      enemies.push({
        x: Math.cos(event.angle) * config.arena_radius,
        y: Math.sin(event.angle) * config.arena_radius,
        hp: foe.hp,
        attack_timer: 0,
      });
      scheduleIndex += 1;
      spawned += 1;
    }

    if (regen > 0 && player.hp > 0) {
      player.hp = Math.min(player.max_hp, player.hp + regen * dt);
    }

    let alive = enemies.filter((e) => e.hp > 0);

    poisonTimer += dt;
    if (poison.dmg > 0) {
      while (poisonTimer >= 1) {
        poisonTimer -= 1;
        for (const e of alive) {
          if (e.hp <= 0) continue;
          if (Math.hypot(e.x, e.y) <= poison.radius) {
            e.hp -= poison.dmg;
            if (e.hp <= 0) kills += 1;
          }
        }
      }
      alive = enemies.filter((e) => e.hp > 0);
    } else {
      while (poisonTimer >= 1) poisonTimer -= 1;
    }

    attackTimer += dt;
    while (attackTimer >= playerCooldown) {
      attackTimer -= playerCooldown;
      if (!alive.length) break;
      alive.sort((a, b) => (a.x * a.x + a.y * a.y) - (b.x * b.x + b.y * b.y));
      const target = alive[0];
      facing = Math.atan2(target.y, target.x);
      const reach = stats.range;
      let struck = 0;
      const allowed = 1 + extraTargets;
      for (const e of alive) {
        if (struck >= allowed) break;
        if (Math.hypot(e.x, e.y) > reach) break;
        e.hp -= stats.dmg;
        struck += 1;
        if (e.hp <= 0) {
          kills += 1;
          if (lifesteal > 0) player.hp = Math.min(player.max_hp, player.hp + lifesteal);
        }
      }
      alive = enemies.filter((e) => e.hp > 0);
    }

    // Enemies move toward the player; those already in range crowd around and
    // attack. Only meleeCapacity of the closest in-range enemies can strike at
    // once, so a packed horde does not deal unbounded simultaneous damage.
    const inRange = [];
    for (const e of alive) {
      const dist = Math.hypot(e.x, e.y);
      if (dist > foe.range) {
        let speed = foe.speed;
        if (frost.radius > 0 && dist <= frost.radius) speed *= 1 - frost.slow;
        const step = Math.min(speed * dt, dist - foe.range);
        if (dist > 0) {
          e.x -= (e.x / dist) * step;
          e.y -= (e.y / dist) * step;
        }
      } else {
        inRange.push(e);
      }
    }
    inRange.sort((a, b) => (a.x * a.x + a.y * a.y) - (b.x * b.x + b.y * b.y));
    const attackers = inRange.slice(0, meleeCapacity);
    for (const e of attackers) {
      e.attack_timer += dt;
      while (e.attack_timer >= enemyCooldown) {
        e.attack_timer -= enemyCooldown;
        player.hp -= foe.dmg;
      }
    }

    if (player.hp <= 0) {
      player.hp = 0;
      died = true;
      break;
    }

    if (scheduleIndex >= totalToSpawn && !enemies.some((e) => e.hp > 0)) {
      break;
    }
  }

  const cleared = !died && scheduleIndex >= totalToSpawn && !enemies.some((e) => e.hp > 0);
  return {
    wave,
    spawned,
    kills,
    cleared,
    died,
    facing: Math.round(facing * 1000) / 1000,
    hp_before: Math.round(hpBefore * 1000) / 1000,
    hp_after: Math.round(player.hp * 1000) / 1000,
    duration_seconds: Math.round(time * 1000) / 1000,
  };
}

// Drive a whole run locally using a policy callback. policy(wave, offers, player)
// must return the index (0, 1, or 2) of the augment to take after a cleared
// wave. Used for planning; the live server steps wave by wave instead.
export function simulateRun(config, seed, policy) {
  const player = createPlayer(config);
  let score = 0;
  let lastWave = 0;
  let endReason = "cleared_all_waves";
  for (let wave = 1; wave <= config.wave_count; wave += 1) {
    if (wave > 1) {
      player.max_hp += config.player_scale.max_hp;
      player.hp += config.player_scale.max_hp;
    }
    const report = simulateWave(config, player, wave, seed);
    score += report.kills * config.scoring.kill_points;
    lastWave = wave;
    if (report.died) {
      endReason = "player_died";
      break;
    }
    score += config.scoring.wave_clear_bonus * wave;
    if (wave < config.wave_count) {
      const offers = offersFor(seed, wave);
      const choice = policy(wave, offers, player);
      applyAugment(player, offers[Math.max(0, Math.min(2, choice))], wave);
    }
  }
  score += Math.round(player.hp) * config.scoring.survival_hp_bonus;
  return { score, last_wave: lastWave, end_reason: endReason, hp: Math.round(player.hp * 1000) / 1000 };
}
