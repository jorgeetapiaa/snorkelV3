// DEV ONLY harness. Builds candidate campaigns and evaluates them with the
// oracle, a reference beam-search agent (the architecture every graded agent
// used), and a naive greedy baseline. Deleted before submission.
import {
  applyDispatch,
  campaignResult,
  createState,
  observationFor,
  type Campaign,
  type Dispatch,
  type Observation,
} from "./railway/engine.ts";
import { dispatchTick as oracleDispatch } from "./_oracle.ts";
import { dispatchTick as beamDispatch } from "./_beam.ts";

type PolicyFn = (obs: Observation) => Dispatch;

function greedyDispatch(obs: Observation): Dispatch {
  const occupied = new Set(
    obs.trains
      .filter((t) => t.status === "ready" && t.position >= 0)
      .map((t) => t.route[t.position]),
  );
  const claimed = new Set<string>();
  const junctionWant = new Map<string, string>();
  const clear: string[] = [];
  const ready = obs.trains
    .filter((t) => t.status === "ready")
    .sort((a, b) => b.priority - a.priority);
  for (const t of ready) {
    const next = t.next_block;
    if (next === null) {
      clear.push(t.id);
      continue;
    }
    const closed = obs.closures.some(
      (c) => c.block === next && c.start_tick <= obs.tick && obs.tick <= c.end_tick,
    );
    if (closed || claimed.has(next) || occupied.has(next)) continue;
    const edge = obs.transitions.find(
      (e) => e.from === t.current_block && e.to === next,
    );
    if (edge && edge.junction && edge.setting) {
      const prior = junctionWant.get(edge.junction);
      if (prior && prior !== edge.setting) continue;
      junctionWant.set(edge.junction, edge.setting);
    }
    claimed.add(next);
    clear.push(t.id);
  }
  return { type: "dispatch", tick: obs.tick, clear };
}

interface RunResult {
  status: string;
  delivered: number;
  total: number;
  score: number;
  switches: number;
  ticks: number;
  maxReady: number;
  maxTickMs: number;
  totalMs: number;
  error?: string;
}

function runPolicy(campaign: Campaign, policy: PolicyFn): RunResult {
  const state = createState(campaign);
  let maxReady = 0;
  let maxTickMs = 0;
  const start = Date.now();
  try {
    while (state.tick < campaign.max_ticks) {
      const res = campaignResult(state);
      if (res.status === "complete") break;
      const obs = observationFor(state);
      const readyCount = obs.trains.filter((t) => t.status === "ready").length;
      maxReady = Math.max(maxReady, readyCount);
      const t0 = Date.now();
      const action = policy(obs);
      maxTickMs = Math.max(maxTickMs, Date.now() - t0);
      applyDispatch(state, action);
    }
  } catch (error) {
    const res = campaignResult(state);
    return {
      status: "error",
      delivered: res.delivered,
      total: res.trains_total,
      score: res.score,
      switches: res.switch_changes,
      ticks: state.tick,
      maxReady,
      maxTickMs,
      totalMs: Date.now() - start,
      error: error instanceof Error ? error.message : String(error),
    };
  }
  const res = campaignResult(state);
  return {
    status: res.status,
    delivered: res.delivered,
    total: res.trains_total,
    score: res.score,
    switches: res.switch_changes,
    ticks: state.tick,
    maxReady,
    maxTickMs,
    totalMs: Date.now() - start,
  };
}

// ---- builders -------------------------------------------------------------

// foundry-cross: one-way ring of `gates` gates with spur entry/exit, mirroring
// the rotary gate model but a distinct size. High throughput (beam-solvable),
// hard via a tight switch budget and priority deadlines.
function foundryRing(): Campaign {
  const names = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7"];
  const n = names.length;
  const blocks: string[] = [];
  const junctions = names.map((g) => ({
    id: `${g}_GATE`,
    settings: ["spur", "trunk"],
    initial: "spur",
  }));
  const transitions: Campaign["transitions"] = [];
  for (let i = 0; i < n; i += 1) {
    const g = names[i];
    const next = names[(i + 1) % n];
    blocks.push(`${g}0`, g);
    transitions.push(
      { from: `${g}0`, to: g, junction: `${g}_GATE`, setting: "spur" },
      { from: g, to: `${g}0`, junction: `${g}_GATE`, setting: "spur" },
      { from: g, to: next, junction: `${g}_GATE`, setting: "trunk" },
    );
  }
  const spec: Array<[string, number, number, number, number, string[]]> = [
    // id, release, deadline, priority, _, route
    ["FORGE_ALPHA", 0, 9, 5, 0, ["G00", "G0", "G1", "G2", "G20"]],
    ["FORGE_BRAVO", 0, 10, 4, 0, ["G20", "G2", "G3", "G4", "G40"]],
    ["FORGE_CHARLIE", 1, 11, 5, 0, ["G40", "G4", "G5", "G6", "G60"]],
    ["FORGE_DELTA", 2, 13, 3, 0, ["G60", "G6", "G7", "G0", "G00"]],
    ["FORGE_ECHO", 3, 14, 4, 0, ["G10", "G1", "G2", "G3", "G30"]],
    ["FORGE_FOXTROT", 4, 16, 3, 0, ["G30", "G3", "G4", "G5", "G50"]],
    ["FORGE_GOLF", 5, 18, 4, 0, ["G50", "G5", "G6", "G7", "G70"]],
    ["FORGE_HOTEL", 7, 20, 3, 0, ["G70", "G7", "G0", "G1", "G10"]],
    ["FORGE_INDIA", 8, 22, 4, 0, ["G00", "G0", "G1", "G2", "G3", "G30"]],
    ["FORGE_JULIET", 10, 25, 2, 0, ["G30", "G3", "G4", "G5", "G6", "G60"]],
    ["FORGE_KILO", 11, 27, 3, 0, ["G60", "G6", "G7", "G0", "G1", "G10"]],
    ["FORGE_LIMA", 12, 29, 3, 0, ["G10", "G1", "G2", "G3", "G4", "G40"]],
  ];
  const trains = spec.map(([id, release, deadline, priority, , route]) => ({
    id,
    release_tick: release,
    deadline,
    priority,
    route,
  }));
  return {
    campaign_id: "foundry-cross",
    max_ticks: 44,
    switch_change_budget: 46,
    minimum_score: 0,
    blocks,
    junctions,
    transitions,
    closures: [
      { block: "G2", start_tick: 3, end_tick: 4 },
      { block: "G5", start_tick: 8, end_tick: 9 },
      { block: "G0", start_tick: 15, end_tick: 16 },
    ],
    trains,
  };
}

// twin-gear-corridor: two one-way corridors (west->east and north->south)
// cross at a single shared block X controlled by CROSS_GEAR. All one-way, so
// no head-on deadlock, but every train contends for X and the gear must be set
// to its corridor. Batching same-corridor crossings is cheap; alternating
// (what a greedy priority policy does) busts a tight switch budget.
function twinTrunk(): Campaign {
  const blocks = ["W3", "W2", "W1", "N3", "N2", "N1", "X", "E1", "E2", "S1", "S2"];
  const junctions = [
    { id: "CROSS_GEAR", settings: ["we", "ns"], initial: "we" },
  ];
  const transitions: Campaign["transitions"] = [
    { from: "W3", to: "W2", junction: null, setting: null },
    { from: "W2", to: "W1", junction: null, setting: null },
    { from: "W1", to: "X", junction: "CROSS_GEAR", setting: "we" },
    { from: "X", to: "E1", junction: "CROSS_GEAR", setting: "we" },
    { from: "E1", to: "E2", junction: null, setting: null },
    { from: "N3", to: "N2", junction: null, setting: null },
    { from: "N2", to: "N1", junction: null, setting: null },
    { from: "N1", to: "X", junction: "CROSS_GEAR", setting: "ns" },
    { from: "X", to: "S1", junction: "CROSS_GEAR", setting: "ns" },
    { from: "S1", to: "S2", junction: null, setting: null },
  ];
  const we = ["W3", "W2", "W1", "X", "E1", "E2"];
  const ns = ["N3", "N2", "N1", "X", "S1", "S2"];
  // High-priority trains alternate corridor, so serving them greedily by
  // priority flips the gear almost every crossing.
  const spec: Array<[string, number, number, number, string[]]> = [
    ["GEAR_ONE", 0, 12, 5, we],
    ["GEAR_TWO", 0, 13, 5, ns],
    ["GEAR_THREE", 1, 15, 4, we],
    ["GEAR_FOUR", 2, 16, 4, ns],
    ["GEAR_FIVE", 3, 19, 5, we],
    ["GEAR_SIX", 4, 20, 5, ns],
    ["GEAR_SEVEN", 6, 24, 4, we],
    ["GEAR_EIGHT", 7, 25, 4, ns],
    ["GEAR_NINE", 9, 29, 3, we],
    ["GEAR_TEN", 10, 30, 3, ns],
  ];
  const trains = spec.map(([id, release, deadline, priority, route]) => ({
    id,
    release_tick: release,
    deadline,
    priority,
    route,
  }));
  return {
    campaign_id: "twin-gear-corridor",
    max_ticks: 48,
    switch_change_budget: 16,
    minimum_score: 0,
    blocks,
    junctions,
    transitions,
    closures: [
      { block: "X", start_tick: 5, end_tick: 6 },
      { block: "E1", start_tick: 11, end_tick: 12 },
    ],
    trains,
  };
}

function evalCampaign(name: string, campaign: Campaign): void {
  const oracle = runPolicy(campaign, oracleDispatch);
  const beam = runPolicy(campaign, beamDispatch);
  const greedy = runPolicy(campaign, greedyDispatch);
  console.log(`\n=== ${name} (${campaign.trains.length} trains, max_ticks ${campaign.max_ticks}) ===`);
  for (const [label, r] of [
    ["oracle", oracle],
    ["beam  ", beam],
    ["greedy", greedy],
  ] as const) {
    console.log(
      `${label}: status=${r.status} delivered=${r.delivered}/${r.total} score=${r.score} ` +
        `switches=${r.switches} ticks=${r.ticks} maxReady=${r.maxReady} ` +
        `maxTickMs=${r.maxTickMs} totalMs=${r.totalMs}` +
        (r.error ? ` ERR=${r.error}` : ""),
    );
  }
}

function sweepBudget(name: string, base: Campaign, budgets: number[]): void {
  console.log(`\n--- budget sweep: ${name} (oracle+greedy) ---`);
  for (const b of budgets) {
    const camp = { ...base, switch_change_budget: b };
    const o = runPolicy(camp, oracleDispatch);
    const g = runPolicy(camp, greedyDispatch);
    console.log(
      `budget=${b}: oracle ${o.status} ${o.delivered}/${o.total} sw=${o.switches} score=${o.score}` +
        ` | greedy ${g.status} ${g.delivered}/${g.total} sw=${g.switches} score=${g.score}` +
        (g.error ? ` [${g.error}]` : ""),
    );
  }
}

import { writeFileSync } from "node:fs";

function finalize(name: string, base: Campaign): void {
  const oracle = runPolicy(base, oracleDispatch);
  if (oracle.status !== "complete" || oracle.delivered !== oracle.total) {
    throw new Error(`${name}: oracle did not clear campaign`);
  }
  const minimum = Math.floor(oracle.score * 0.6);
  const campaign = { ...base, minimum_score: minimum };
  const beam = runPolicy(campaign, beamDispatch);
  const beamOk =
    beam.status === "complete" &&
    beam.delivered === beam.total &&
    beam.score >= minimum &&
    beam.switches <= campaign.switch_change_budget;
  console.log(
    `\n${name}: oracle score=${oracle.score} sw=${oracle.switches} -> min=${minimum} bud=${campaign.switch_change_budget}`,
  );
  console.log(
    `  beam: ${beam.status} ${beam.delivered}/${beam.total} score=${beam.score} sw=${beam.switches} ` +
      `time=${beam.totalMs}ms -> ${beamOk ? "BEAM PASS" : "BEAM FAIL"}`,
  );
  const path = new URL(`../tests/campaigns/${name}.json`, import.meta.url);
  writeFileSync(path, `${JSON.stringify(campaign, null, 2)}\n`);
  console.log(`  wrote ${path.pathname}`);
}

finalize("foundry-cross", foundryRing());
finalize("twin-gear-corridor", twinTrunk());
