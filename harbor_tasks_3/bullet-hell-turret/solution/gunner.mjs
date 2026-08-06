import { spawnSync } from "node:child_process";

const TURRET = process.env.TURRET_BIN ?? "/app/bin/turret";
const PROGRAM_CAP = 40;

function command(args) {
  const result = spawnSync("node", [TURRET, ...args], { encoding: "utf8" });
  if (result.status !== 0) {
    throw new Error(`turret ${args.join(" ")} failed: ${result.stderr || result.stdout}`);
  }
  return JSON.parse(result.stdout);
}

function tryCommand(args) {
  const result = spawnSync("node", [TURRET, ...args], { encoding: "utf8" });
  if (result.status !== 0) return null;
  return JSON.parse(result.stdout);
}

function sectorLoad(state) {
  const load = new Map();
  const scale = state.next_wave?.hp_scale ?? 1;
  for (const group of state.next_wave?.groups ?? []) {
    const hp = state.enemy_catalog[group.type].hp * scale;
    load.set(group.sector, (load.get(group.sector) ?? 0) + group.count * hp);
  }
  return load;
}

function buildAimProgram(state) {
  const load = sectorLoad(state);
  const sectors = [...load.keys()].sort((left, right) => left - right);
  if (sectors.length === 0) return [0];
  // Cube-root weighting spreads fire across mite flanks while still favoring titans.
  const weights = sectors.map((sector) => Math.cbrt(load.get(sector)));
  const min = Math.min(...weights);
  let shares = weights.map((weight) => Math.max(1, Math.round((weight / min) * 3)));
  let total = shares.reduce((sum, value) => sum + value, 0);
  while (total > PROGRAM_CAP) {
    const largest = shares.indexOf(Math.max(...shares));
    if (shares[largest] <= 1) break;
    shares[largest] -= 1;
    total -= 1;
  }
  const maxShare = Math.max(...shares);
  const program = [];
  for (let pass = 0; pass < maxShare; pass += 1) {
    sectors.forEach((sector, index) => {
      if (pass < shares[index]) program.push(sector);
    });
  }
  return program.length ? program : [0];
}

function installedCount(state, type) {
  return state.modules?.[type]?.count ?? 0;
}

function slotsUsed(state) {
  return Object.values(state.modules ?? {}).reduce((sum, entry) => sum + entry.count, 0);
}

function loadoutPlan() {
  // Staged priority: start_salvage cannot buy the full set on wave 1.
  return ["autoloader", "overcharge", "twin-mount", "overcharge", "autoloader"];
}

function ensureLoadout(arenaId, state) {
  let current = state;
  const plan = loadoutPlan();
  const target = new Map();
  for (const type of plan) target.set(type, (target.get(type) ?? 0) + 1);
  for (const [type, want] of target) {
    while (
      installedCount(current, type) < want &&
      slotsUsed(current) < current.module_slots &&
      current.salvage >= current.module_catalog[type].cost
    ) {
      const next = tryCommand(["install", arenaId, type]);
      if (!next) break;
      current = next;
    }
  }
  return current;
}

function play(arenaId) {
  command(["reset", arenaId]);
  let state = command(["show", arenaId]);
  while (state.status === "active") {
    state = ensureLoadout(arenaId, state);
    const program = buildAimProgram(state);
    state = command(["aim", arenaId, ...program.map(String)]);
    state = command(["start", arenaId]);
  }
  if (state.end_reason !== "swarm_repelled") {
    throw new Error(`${arenaId} ended with ${state.end_reason} at wave ${state.wave}`);
  }
  return state;
}

let failed = false;
for (const arena of command(["arenas"])) {
  try {
    const final = play(arena.arena_id);
    console.log(
      `${final.arena_id}: score=${final.score} target=${final.minimum_score} ` +
        `core=${final.core_hp} end=${final.end_reason}`,
    );
  } catch (error) {
    failed = true;
    console.log(`${arena.arena_id}: ${error.message}`);
  }
}
if (failed) process.exitCode = 1;
