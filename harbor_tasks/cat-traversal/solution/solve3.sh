#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { CatTraversalGame } from "/app/src/game/index.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver3.mjs <base_url>");

const SA_RESTARTS = 6;
const SA_ITERATIONS = 350;
const SA_INITIAL_TEMP = 18000;
const SA_COOLING = 0.985;
const FINAL_HILL_RESTARTS = 6;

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

const DIRECTIONS = ["north", "south", "east", "west"];
const COMMAND_TYPES_BUILDING = ["turn_north", "turn_south", "turn_east", "turn_west", "stomp", "powerup"];
const COMMAND_TYPES_POWERPLANT = ["turn_north", "turn_south", "turn_east", "turn_west"];

function commandCost(name) {
  if (name === "stomp" || name === "powerup") return 30;
  if (name && name.startsWith("turn_")) return 10;
  return 0;
}
function planTotalCost(commands) { return commands.reduce((a, c) => a + commandCost(c.command), 0); }

function simulatePlan(seed, level, plan) {
  const game = new CatTraversalGame(seed, level, () => ({}));
  return game.submitPlan({ ...plan, totalCost: plan.totalCost ?? 0 });
}

function planScore(seed, level, plan) {
  try { return simulatePlan(seed, level, plan).score; } catch (e) { return -Infinity; }
}

function fitness(seed, level, plan) {
  const result = simulatePlan(seed, level, plan);
  let bonus = 0;
  for (const cat of result.cats) {
    if (cat.state === "arrived") continue;
    if (cat.state === "dead") { bonus -= 200; continue; }
    const bed = result.city.beds.find((b) => b.cat_id === cat.id);
    if (!bed) continue;
    const dx = Math.abs(cat.position[0] - bed.position[0]);
    const dy = Math.abs(cat.position[1] - bed.position[1]);
    bonus -= (dx + dy) * 30;
  }
  return result.score + bonus;
}

function bestInitialDirections(seed, level, baseCommands) {
  let best = null, bestScore = -Infinity;
  for (const cd of DIRECTIONS) for (const md of DIRECTIONS) for (const kd of DIRECTIONS) {
    const plan = {
      directions: { catzilla: cd, meowza: md, kingclaw: kd },
      commands: baseCommands.map((c) => ({ ...c })),
      totalCost: planTotalCost(baseCommands),
    };
    const s = planScore(seed, level, plan);
    if (s > bestScore) { bestScore = s; best = plan; }
  }
  return { plan: best, score: bestScore };
}

function candidateSlots(state) {
  const slots = [];
  for (const b of state.city.buildings) {
    for (let f = 0; f < b.total_floors; f += 1) slots.push({ building_id: b.building_id, floor: f, type: b.type });
  }
  return slots;
}

function commandsForSlot(slot) { return slot.type === "powerplant" ? COMMAND_TYPES_POWERPLANT : COMMAND_TYPES_BUILDING; }
function withinBudget(commands, budget) { return planTotalCost(commands) <= budget; }
function commandsByKey(commands) { return new Map(commands.map((c) => [`${c.building_id}:${c.floor}`, c])); }

function* localMoves(plan, slots, budget) {
  for (const slot of slots) {
    const slotKey = `${slot.building_id}:${slot.floor}`;
    const filtered = plan.commands.filter((c) => `${c.building_id}:${c.floor}` !== slotKey);
    yield filtered;
    for (const cmd of commandsForSlot(slot)) {
      const trial = [...filtered, { building_id: slot.building_id, floor: slot.floor, command: cmd }];
      if (withinBudget(trial, budget)) yield trial;
    }
  }
}

function climb(seed, level, startPlan, slots, budget) {
  let plan = { ...startPlan, commands: [...startPlan.commands] };
  let bestScore = planScore(seed, level, plan);
  let improved = true;
  let iter = 0;
  while (improved && iter < 14) {
    improved = false;
    iter += 1;
    for (const trial of localMoves(plan, slots, budget)) {
      const trialPlan = { directions: { ...plan.directions }, commands: trial, totalCost: planTotalCost(trial) };
      const s = planScore(seed, level, trialPlan);
      if (s > bestScore) { bestScore = s; plan = trialPlan; improved = true; }
    }
    const re = bestInitialDirections(seed, level, plan.commands);
    if (re.score > bestScore) { bestScore = re.score; plan = re.plan; improved = true; }
  }
  return { plan, score: bestScore };
}

function mulberry(seed) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function randomRestart(slots, budget, rng, density = 0.5) {
  const directions = { catzilla: DIRECTIONS[(rng() * 4) | 0], meowza: DIRECTIONS[(rng() * 4) | 0], kingclaw: DIRECTIONS[(rng() * 4) | 0] };
  const used = new Set();
  const commands = [];
  let cost = 0;
  const slotList = [...slots].sort(() => rng() - 0.5);
  for (const slot of slotList) {
    if (rng() > density) continue;
    const slotKey = `${slot.building_id}:${slot.floor}`;
    if (used.has(slotKey)) continue;
    const opts = commandsForSlot(slot);
    const cmd = opts[(rng() * opts.length) | 0];
    const c = commandCost(cmd);
    if (cost + c > budget) continue;
    cost += c;
    used.add(slotKey);
    commands.push({ building_id: slot.building_id, floor: slot.floor, command: cmd });
  }
  return { directions, commands, totalCost: cost };
}

function neighborPlan(plan, slots, budget, rng) {
  const move = rng();
  const next = {
    directions: { ...plan.directions },
    commands: plan.commands.map((c) => ({ ...c })),
    totalCost: plan.totalCost,
  };
  if (move < 0.15) {
    const which = ["catzilla", "meowza", "kingclaw"][(rng() * 3) | 0];
    next.directions[which] = DIRECTIONS[(rng() * 4) | 0];
    return next;
  }
  const slot = slots[(rng() * slots.length) | 0];
  const slotKey = `${slot.building_id}:${slot.floor}`;
  const idx = next.commands.findIndex((c) => `${c.building_id}:${c.floor}` === slotKey);
  if (move < 0.45 && idx >= 0) {
    next.commands.splice(idx, 1);
    next.totalCost = planTotalCost(next.commands);
    return next;
  }
  const opts = commandsForSlot(slot);
  const cmd = opts[(rng() * opts.length) | 0];
  if (idx >= 0) next.commands.splice(idx, 1);
  const trial = [...next.commands, { building_id: slot.building_id, floor: slot.floor, command: cmd }];
  if (!withinBudget(trial, budget)) return next;
  next.commands = trial;
  next.totalCost = planTotalCost(trial);
  return next;
}

function simulatedAnnealing(seed, level, startPlan, slots, budget, rng) {
  let current = startPlan;
  let currentFit = fitness(seed, level, current);
  let best = current;
  let bestScore = planScore(seed, level, current);
  let temp = SA_INITIAL_TEMP;
  for (let i = 0; i < SA_ITERATIONS; i += 1) {
    const candidate = neighborPlan(current, slots, budget, rng);
    const candFit = fitness(seed, level, candidate);
    const delta = candFit - currentFit;
    if (delta > 0 || Math.exp(delta / Math.max(1, temp)) > rng()) {
      current = candidate;
      currentFit = candFit;
      const realScore = planScore(seed, level, current);
      if (realScore > bestScore) { bestScore = realScore; best = current; }
    }
    temp *= SA_COOLING;
  }
  return { plan: best, score: bestScore };
}

async function solve() {
  const state = await request("GET", "/state");
  const seed = state.seed;
  const level = state.level;
  const budget = state.budget.starting;
  const slots = candidateSlots(state);
  const rng = mulberry(seed * 524287 + level * 131 + 41);

  let best = bestInitialDirections(seed, level, []);
  best = climb(seed, level, best.plan, slots, budget);

  for (let r = 0; r < SA_RESTARTS; r += 1) {
    const density = 0.25 + (r / SA_RESTARTS) * 0.55;
    const start = r === 0 ? best.plan : randomRestart(slots, budget, rng, density);
    const annealed = simulatedAnnealing(seed, level, start, slots, budget, rng);
    if (annealed.score > best.score) best = annealed;
    const climbed = climb(seed, level, annealed.plan, slots, budget);
    if (climbed.score > best.score) best = climbed;
  }

  for (let r = 0; r < FINAL_HILL_RESTARTS; r += 1) {
    const start = randomRestart(slots, budget, rng, 0.4 + r * 0.1);
    const climbed = climb(seed, level, start, slots, budget);
    if (climbed.score > best.score) best = climbed;
  }

  console.log(`solver3.mjs: seed=${seed} level=${level} predicted_score=${best.score} commands=${best.plan.commands.length} cost=${best.plan.totalCost}`);
  const result = await request("POST", "/plan", best.plan);
  console.log(`Cat Traversal level ${level} final score=${result.score} arrivals=[${(result.arrivals || []).join(",")}]`);
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
