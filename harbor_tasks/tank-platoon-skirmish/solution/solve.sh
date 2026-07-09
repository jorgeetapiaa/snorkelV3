#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

write_solver() {
  local target="$1"
  cat > "$target" <<'JS'
import { TankPlatoonGame, resolveTurn } from "/app/src/game/index.mjs";
import {
  AP_VS_SOFT,
  HE_SOAK,
  HIT_MAX,
  HIT_MIN,
  MARGINAL_BAND,
  PARTIAL_MULT,
  YOUR_ACC_FROM_CONCEAL,
} from "/app/src/game/combat.mjs";

const baseUrl = process.argv[2];
if (!baseUrl) throw new Error("Usage: node <solver> <base_url>");

async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["content-type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`${baseUrl}${path}`, options);
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path} ${response.status}: ${text}`);
  return JSON.parse(text);
}

// Tactical policy for a single tank in a single engagement, reading the run state
// directly. It fires the killing blow when it can, screens dangerous exchanges
// with smoke when the enemy gun catches even the turret, anchors in a hull-down
// position when the enemy would otherwise punch through its hull but not its
// turret, flanks for the soft side armor when it cannot crack the front, spots and
// uses high explosive against hidden soft targets, and rotates in a capable tank
// when the active one cannot hurt the enemy or is badly damaged. The "anchor"
// style additionally holds a turret-safe tank hull-down against a front it can
// only catch at a marginal angle, grinding the enemy down instead of exposing the
// hull on a flank run.
function baseDecide(run, style) {
  const a = run.platoon[run.active];
  const e = run.enemy;
  if (!e || !e.alive) return { type: "hull_down" };
  const live = run.platoon.filter((t) => t.alive);
  if (!a.alive) {
    const t =
      live.filter((x) => x.gun_pen >= e.side_armor || e.soft).sort((x, y) => y.hp - x.hp)[0] ||
      live.sort((x, y) => y.hp - x.hp)[0];
    return { type: "switch", index: t.id };
  }
  const ready = run.stance.cooldown === 0;
  const canFront = a.gun_pen >= e.front_armor;
  const canSide = a.gun_pen >= e.side_armor;
  const face = run.stance.flanking ? e.side_armor : e.front_armor;
  const apDmg = (armor) => {
    let d;
    if (a.gun_pen >= armor) d = a.ap_damage;
    else if (a.gun_pen >= armor * MARGINAL_BAND) d = Math.floor(a.ap_damage * PARTIAL_MULT);
    else d = 0;
    if (e.soft) d = Math.floor(d * AP_VS_SOFT);
    return d;
  };
  const heDmg = (armor) => Math.max(2, Math.floor(a.he_damage - armor * HE_SOAK));
  const apD = apDmg(face);
  const heD = heDmg(face);
  if (ready) {
    if (apD > 0 && apD >= e.hp && a.ammo.ap > 0) return { type: "fire_ap" };
    if (heD >= e.hp && a.ammo.he > 0) return { type: "fire_he" };
  }
  if (a.hp <= a.max_hp * 0.25) {
    const fresh = live
      .filter((t) => t.id !== a.id && t.hp >= a.max_hp * 0.5 && (t.gun_pen >= e.side_armor || e.soft))
      .sort((x, y) => y.hp - x.hp);
    if (fresh.length && e.hp > apD) return { type: "switch", index: fresh[0].id };
  }
  const marginalFront = a.gun_pen >= e.front_armor * MARGINAL_BAND;
  const turretSafe = e.gun_pen < a.turret_armor * MARGINAL_BAND;
  const anchor = style === "anchor" && !e.soft && turretSafe && marginalFront && !canFront;
  if (!e.soft && !canFront && !canSide && !anchor) {
    const t = live
      .filter((t) => t.id !== a.id && (t.gun_pen >= e.front_armor || t.gun_pen >= e.side_armor))
      .sort((x, y) => y.hp - x.hp)[0];
    if (t) return { type: "switch", index: t.id };
  }
  const turretMarginal = e.gun_pen >= a.turret_armor * MARGINAL_BAND;
  if (!e.soft && turretMarginal && run.stance.smoke_turns === 0 && a.ammo.smoke > 0 && ready) {
    return { type: "smoke" };
  }
  const ePensHull = e.gun_pen >= a.hull_armor;
  const turretFull = e.gun_pen >= a.turret_armor;
  if (anchor) {
    if (!run.stance.hull_down) return { type: "hull_down" };
    if (ready && a.ammo.ap > 0 && apD > 0) return { type: "fire_ap" };
    if (ready && a.ammo.he > 0 && heD >= apD) return { type: "fire_he" };
    if (ready && a.ammo.ap > 0) return { type: "fire_ap" };
    return { type: "spot" };
  }
  if (!run.stance.hull_down && !run.stance.flanking && ePensHull && !turretFull && !(!canFront && canSide)) {
    return { type: "hull_down" };
  }
  if (!e.soft && !canFront && canSide && !run.stance.flanking) return { type: "flank" };
  const hit = Math.max(HIT_MIN, Math.min(HIT_MAX, a.accuracy + run.stance.aim - e.concealment * YOUR_ACC_FROM_CONCEAL));
  if (e.soft) {
    if (hit < 0.6 && e.concealment > 0.05) return { type: "spot" };
    if (ready && a.ammo.he > 0) return { type: "fire_he" };
    if (ready && a.ammo.ap > 0) return { type: "fire_ap" };
    if (e.concealment > 0.05) return { type: "spot" };
    return { type: "hull_down" };
  }
  if (ready) {
    if ((canFront || (run.stance.flanking && canSide)) && a.ammo.ap > 0) return { type: "fire_ap" };
    if (a.ammo.he > 0) return { type: "fire_he" };
    if (a.ammo.ap > 0) return { type: "fire_ap" };
  }
  if (hit < 0.55 && e.concealment > 0.05) return { type: "spot" };
  if (!run.stance.hull_down && !run.stance.flanking) return { type: "hull_down" };
  return { type: "spot" };
}

function platoonHp(run) {
  return run.platoon.reduce((sum, t) => sum + (t.alive ? t.hp : 0), 0);
}

// Simulate the current engagement to its end with a chosen tank leading and a
// chosen style, since the battle is a pure function of the seed and the actions
// taken.
function simulateEngagement(source, cfg, lead, style) {
  const run = JSON.parse(JSON.stringify(source));
  const start = run.enemyIndex;
  if (lead !== run.active && run.platoon[lead].alive) {
    try {
      resolveTurn(run, cfg, { type: "switch", index: lead });
    } catch (err) {
      /* ignore illegal switch */
    }
  }
  let guard = 0;
  while (run.status !== "complete" && run.enemyIndex === start && guard < cfg.turn_cap + 3) {
    guard += 1;
    try {
      resolveTurn(run, cfg, baseDecide(run, style));
    } catch (err) {
      try {
        resolveTurn(run, cfg, { type: "spot" });
      } catch (err2) {
        break;
      }
    }
  }
  const cleared = run.enemyIndex > start || run.end_reason === "gauntlet_cleared";
  const lost = run.end_reason === "platoon_lost" || run.end_reason === "stalemate";
  return { cleared, lost, hp: platoonHp(run) };
}

// Pick which tank should lead the current engagement, and in which style, by
// simulating each combination and keeping the one that clears the engagement with
// the most surviving platoon health.
function choosePlan(run, cfg) {
  const live = run.platoon.filter((t) => t.alive);
  let best = null;
  for (const t of live) {
    for (const style of ["flank", "anchor"]) {
      const r = simulateEngagement(run, cfg, t.id, style);
      const key = (r.cleared ? 1e7 : 0) + r.hp * 100 - (r.lost ? 1e6 : 0);
      if (!best || key > best.key) best = { key, id: t.id, style };
    }
  }
  return best || { id: run.active, style: "flank" };
}

async function solve() {
  const state = await request("GET", "/state");
  const mirror = new TankPlatoonGame(state.seed, state.level, () => ({}));
  const cfg = mirror.config;
  let planningFor = -1;
  let style = "flank";
  let guard = 0;
  while (mirror.status !== "complete" && guard < 5000) {
    guard += 1;
    const run = mirror.run;
    let action;
    if (run.enemyIndex !== planningFor) {
      planningFor = run.enemyIndex;
      const plan = choosePlan(run, cfg);
      style = plan.style;
      if (plan.id !== run.active && run.platoon[plan.id].alive) {
        action = { type: "switch", index: plan.id };
      } else {
        action = baseDecide(run, style);
      }
    } else {
      action = baseDecide(run, style);
    }
    mirror.act(action);
    await request("POST", "/action", action);
  }
  const final = await request("GET", "/state");
  console.log(
    `solver level=${final.level} seed=${final.seed} score=${final.score} ` +
      `defeated=${final.defeated}/${final.engagements_total} ` +
      `status=${final.status} end_reason=${final.end_reason}`,
  );
}

solve().catch((error) => {
  console.error(error);
  process.exit(1);
});
JS
  chmod +x "$target" 2>/dev/null || true
}

write_solver "$APP_DIR/solver.mjs"
write_solver "$APP_DIR/solver2.mjs"
