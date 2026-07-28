import {
  applyDispatch,
  campaignResult,
  createState,
  observationFor,
  type Campaign,
  type Closure,
  type Dispatch,
  type Observation,
  type TrainSpec,
} from "./railway/engine.ts";

// The whole campaign (all closures and future releases) is visible in every
// observation, so the policy plans the entire timetable once on the first tick
// and then replays the cached decision for each subsequent tick. Recomputing a
// full-horizon search every tick does not scale to the large hidden campaigns;
// a single prioritized plan does.

type Interval = [number, number];

function reconstructCampaign(observation: Observation): Campaign {
  return {
    campaign_id: observation.campaign_id,
    max_ticks: observation.max_ticks,
    switch_change_budget: observation.switch_change_budget,
    minimum_score: observation.minimum_score,
    blocks: [...observation.blocks],
    junctions: observation.junctions.map((junction) => ({
      id: junction.id,
      settings: [...junction.settings],
      initial: junction.initial,
    })),
    transitions: observation.transitions.map((edge) => ({ ...edge })),
    closures: observation.closures.map((closure) => ({ ...closure })),
    trains: observation.trains.map((train) => ({
      id: train.id,
      release_tick: train.release_tick,
      deadline: train.deadline,
      priority: train.priority,
      route: [...train.route],
    })),
  };
}

function isClosedAt(closures: Closure[], block: string, tick: number): boolean {
  return closures.some(
    (closure) =>
      closure.block === block &&
      closure.start_tick <= tick &&
      tick <= closure.end_tick,
  );
}

// Occupancy intervals are given as inclusive observation ticks. Expanding each
// reservation by one tick on both sides guarantees a one-tick gap between two
// trains on the same block, which is sufficient to avoid shared-block, head-on
// swap, and simultaneous-entry violations without reasoning about chain moves.
function blockedIntervals(occupied: Interval[]): Interval[] {
  if (occupied.length === 0) return [];
  const expanded = occupied
    .map(([lo, hi]) => [lo - 1, hi + 1] as Interval)
    .sort((left, right) => left[0] - right[0]);
  const merged: Interval[] = [];
  for (const interval of expanded) {
    const last = merged[merged.length - 1];
    if (last && interval[0] <= last[1] + 1) {
      last[1] = Math.max(last[1], interval[1]);
    } else {
      merged.push([interval[0], interval[1]]);
    }
  }
  return merged;
}

function freeIntervals(occupied: Interval[], horizon: number): Interval[] {
  const blocked = blockedIntervals(occupied);
  const free: Interval[] = [];
  let cursor = 0;
  for (const [lo, hi] of blocked) {
    if (lo > cursor) free.push([cursor, Math.min(lo - 1, horizon)]);
    cursor = Math.max(cursor, hi + 1);
    if (cursor > horizon) break;
  }
  if (cursor <= horizon) free.push([cursor, horizon]);
  return free.filter(([lo, hi]) => lo <= hi);
}

function earliestOpen(
  closures: Closure[],
  block: string,
  lo: number,
  hi: number,
): number {
  for (let tick = Math.max(lo, 0); tick <= hi; tick += 1) {
    if (!isClosedAt(closures, block, tick)) return tick;
  }
  return -1;
}

interface PlanNode {
  routeIndex: number;
  intervalIndex: number;
  arrival: number;
  enterDispatch: number;
  parent: number;
}

// Safe-interval planning for one train over its fixed route, treating every
// block as an exclusive resource with the gap rule above. Returns the dispatch
// ticks on which the train must be cleared (one entry per route block plus a
// final departure), or null when the train cannot be scheduled within budget.
function planTrain(
  campaign: Campaign,
  train: TrainSpec,
  reservations: Map<string, Interval[]>,
): number[] | null {
  const horizon = campaign.max_ticks - 1;
  const route = train.route;
  const length = route.length;
  const safe = route.map((block) =>
    freeIntervals(reservations.get(block) ?? [], horizon),
  );

  const nodes: PlanNode[] = [];
  const best = new Map<string, number>();

  const consider = (
    routeIndex: number,
    intervalIndex: number,
    arrival: number,
    enterDispatch: number,
    parent: number,
  ): void => {
    const key = `${routeIndex},${intervalIndex}`;
    const prior = best.get(key);
    if (prior !== undefined && prior <= arrival) return;
    best.set(key, arrival);
    nodes.push({ routeIndex, intervalIndex, arrival, enterDispatch, parent });
  };

  for (let index = 0; index < safe[0].length; index += 1) {
    const [start, end] = safe[0][index];
    const lo = Math.max(train.release_tick, start - 1);
    const hi = Math.min(end - 1, horizon);
    if (lo > hi) continue;
    const tick = earliestOpen(campaign.closures, route[0], lo, hi);
    if (tick < 0) continue;
    consider(0, index, tick + 1, tick, -1);
  }

  const processed = new Set<number>();
  let goal: { leaveDispatch: number; node: number } | null = null;

  while (true) {
    let chosen = -1;
    for (let index = 0; index < nodes.length; index += 1) {
      if (processed.has(index)) continue;
      if (chosen < 0 || nodes[index].arrival < nodes[chosen].arrival) {
        chosen = index;
      }
    }
    if (chosen < 0) break;
    processed.add(chosen);
    const node = nodes[chosen];
    const key = `${node.routeIndex},${node.intervalIndex}`;
    if (best.get(key) !== node.arrival) continue;
    const [, end] = safe[node.routeIndex][node.intervalIndex];

    if (node.routeIndex === length - 1) {
      const leave = node.arrival;
      if (leave <= Math.min(end, horizon)) {
        if (!goal || leave < goal.leaveDispatch) {
          goal = { leaveDispatch: leave, node: chosen };
        }
      }
      continue;
    }

    const nextIndex = node.routeIndex + 1;
    const nextBlock = route[nextIndex];
    for (let index = 0; index < safe[nextIndex].length; index += 1) {
      const [start2, end2] = safe[nextIndex][index];
      const lo = Math.max(node.arrival, start2 - 1);
      const hi = Math.min(end, end2 - 1, horizon);
      if (lo > hi) continue;
      const tick = earliestOpen(campaign.closures, nextBlock, lo, hi);
      if (tick < 0) continue;
      consider(nextIndex, index, tick + 1, tick, chosen);
    }
  }

  if (!goal) return null;

  const enters = new Array<number>(length).fill(-1);
  let cursor = goal.node;
  while (cursor >= 0) {
    const node = nodes[cursor];
    if (enters[node.routeIndex] < 0) enters[node.routeIndex] = node.enterDispatch;
    cursor = node.parent;
  }
  for (let index = 0; index < length; index += 1) {
    if (enters[index] < 0) return null;
  }

  const clears = [...enters, goal.leaveDispatch];
  for (let index = 1; index < clears.length; index += 1) {
    if (clears[index] <= clears[index - 1]) return null;
  }
  return clears;
}

function buildSchedule(
  campaign: Campaign,
  order: number[],
): Map<number, string[]> | null {
  const reservations = new Map<string, Interval[]>();
  for (const block of campaign.blocks) reservations.set(block, []);
  const perTrain: Array<{ id: string; ticks: number[] }> = [];

  for (const trainIndex of order) {
    const train = campaign.trains[trainIndex];
    const clears = planTrain(campaign, train, reservations);
    if (!clears) return null;
    for (let index = 0; index < train.route.length; index += 1) {
      const arrival = clears[index] + 1;
      const leave = clears[index + 1];
      reservations.get(train.route[index])!.push([arrival, leave]);
    }
    perTrain.push({ id: train.id, ticks: clears });
  }

  const schedule = new Map<number, string[]>();
  for (const { id, ticks } of perTrain) {
    for (const tick of ticks) {
      const clear = schedule.get(tick) ?? [];
      clear.push(id);
      schedule.set(tick, clear);
    }
  }
  return schedule;
}

// Replay a candidate schedule through the real engine to confirm it is legal
// and to read the exact final score. Any illegal dispatch aborts the candidate.
function evaluate(
  campaign: Campaign,
  schedule: Map<number, string[]>,
): { cleared: boolean; score: number } | null {
  const state = createState(campaign);
  while (state.tick < campaign.max_ticks) {
    if (campaignResult(state).status === "complete") break;
    const clear = schedule.get(state.tick) ?? [];
    try {
      applyDispatch(state, { type: "dispatch", tick: state.tick, clear });
    } catch {
      return null;
    }
  }
  const result = campaignResult(state);
  return { cleared: result.status === "complete", score: result.score };
}

function orderings(campaign: Campaign): number[][] {
  const trains = campaign.trains;
  const base = trains.map((_, index) => index);
  const comparators: Array<(a: number, b: number) => number> = [
    (a, b) =>
      trains[b].priority - trains[a].priority ||
      trains[a].deadline - trains[b].deadline ||
      trains[a].release_tick - trains[b].release_tick,
    (a, b) =>
      trains[a].deadline - trains[b].deadline ||
      trains[b].priority - trains[a].priority ||
      trains[a].release_tick - trains[b].release_tick,
    (a, b) =>
      trains[a].release_tick - trains[b].release_tick ||
      trains[a].deadline - trains[b].deadline ||
      trains[b].priority - trains[a].priority,
    (a, b) =>
      trains[a].release_tick - trains[b].release_tick ||
      trains[b].priority - trains[a].priority ||
      trains[a].deadline - trains[b].deadline,
    (a, b) =>
      trains[a].deadline - trains[a].release_tick -
        (trains[b].deadline - trains[b].release_tick) ||
      trains[b].priority - trains[a].priority,
    (a, b) =>
      trains[a].priority - trains[b].priority ||
      trains[a].deadline - trains[b].deadline,
  ];
  const seen = new Set<string>();
  const result: number[][] = [];
  for (const comparator of comparators) {
    const candidate = [...base].sort(comparator);
    const key = candidate.join(",");
    if (seen.has(key)) continue;
    seen.add(key);
    result.push(candidate);
  }
  return result;
}

// Fallback used only if prioritized planning produced no legal full clearance:
// advance ready trains greedily in priority order, keeping each addition only
// when the combined dispatch still validates against the engine.
function greedySchedule(campaign: Campaign): Map<number, string[]> {
  const schedule = new Map<number, string[]>();
  const state = createState(campaign);
  while (state.tick < campaign.max_ticks) {
    if (campaignResult(state).status === "complete") break;
    const observation = observationFor(state);
    const ready = observation.trains
      .filter((train) => train.status === "ready")
      .sort(
        (a, b) =>
          b.priority - a.priority ||
          a.deadline - b.deadline ||
          a.id.localeCompare(b.id),
      );
    let clear: string[] = [];
    for (const train of ready) {
      const trial = [...clear, train.id];
      const probe = structuredClone(state);
      try {
        applyDispatch(probe, { type: "dispatch", tick: state.tick, clear: trial });
        clear = trial;
      } catch {
        /* leave this train waiting on this tick */
      }
    }
    if (clear.length > 0) schedule.set(state.tick, [...clear]);
    applyDispatch(state, { type: "dispatch", tick: state.tick, clear });
  }
  return schedule;
}

function planCampaign(observation: Observation): Map<number, string[]> {
  const campaign = reconstructCampaign(observation);
  let best: { schedule: Map<number, string[]>; score: number } | null = null;
  for (const order of orderings(campaign)) {
    const schedule = buildSchedule(campaign, order);
    if (!schedule) continue;
    const outcome = evaluate(campaign, schedule);
    if (!outcome || !outcome.cleared) continue;
    if (!best || outcome.score > best.score) {
      best = { schedule, score: outcome.score };
    }
  }
  return best ? best.schedule : greedySchedule(campaign);
}

const planCache = new Map<string, Map<number, string[]>>();

export function dispatchTick(observation: Observation): Dispatch {
  let schedule = planCache.get(observation.campaign_id);
  if (!schedule) {
    schedule = planCampaign(observation);
    planCache.set(observation.campaign_id, schedule);
  }
  return {
    type: "dispatch",
    tick: observation.tick,
    clear: [...(schedule.get(observation.tick) ?? [])],
  };
}
