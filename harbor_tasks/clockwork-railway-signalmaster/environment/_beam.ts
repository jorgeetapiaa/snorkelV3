// Reference "agent" policy: the per-tick beam search architecture that every
// evaluated agent converged on. Used only in local dev to gate campaign
// difficulty (an agent-style planner must be able to clear each campaign).
import type { Dispatch, Observation, PublicTrain } from "./railway/engine.ts";

interface SimTrain extends PublicTrain {
  delivered_tick?: number;
}
interface SimState extends Omit<Observation, "trains"> {
  trains: SimTrain[];
}
interface Movement {
  train: SimTrain;
  current: string | null;
  target: string | null;
}

const BEAM_WIDTH = Number(process.env.BEAM_WIDTH ?? "2000");
const TIME_CAP_MS = Number(process.env.BEAM_TIME_CAP_MS ?? "3000");

function closedAt(state: SimState, block: string): boolean {
  return state.closures.some(
    (closure) =>
      closure.block === block &&
      closure.start_tick <= state.tick &&
      state.tick <= closure.end_tick,
  );
}

function movementFor(train: SimTrain): Movement {
  const current =
    train.position >= 0 && train.position < train.route.length
      ? train.route[train.position]
      : null;
  const target =
    train.position + 1 < train.route.length
      ? train.route[train.position + 1]
      : null;
  return { train, current, target };
}

function tryAction(state: SimState, clear: string[]): SimState | null {
  const selected = new Set(clear);
  const moving = new Map<string, Movement>(
    state.trains
      .filter((train) => selected.has(train.id))
      .map((train) => [train.id, movementFor(train)]),
  );
  const targets = new Set<string>();
  for (const movement of moving.values()) {
    if (movement.target === null) continue;
    if (targets.has(movement.target) || closedAt(state, movement.target)) {
      return null;
    }
    targets.add(movement.target);
  }
  const occupants = new Map<string, string>();
  for (const train of state.trains) {
    if (train.status === "ready" && train.position >= 0) {
      occupants.set(train.route[train.position], train.id);
    }
  }
  for (const movement of moving.values()) {
    if (movement.target === null) continue;
    const occupant = occupants.get(movement.target);
    if (occupant && !moving.has(occupant)) return null;
    if (occupant && moving.get(occupant)?.target === movement.current) return null;
  }
  const required = new Map<string, string>();
  for (const movement of moving.values()) {
    if (movement.current === null || movement.target === null) continue;
    const edge = state.transitions.find(
      (transition) =>
        transition.from === movement.current &&
        transition.to === movement.target,
    );
    if (!edge) return null;
    if (edge.junction === null || edge.setting === null) continue;
    const prior = required.get(edge.junction);
    if (prior && prior !== edge.setting) return null;
    required.set(edge.junction, edge.setting);
  }
  const next = structuredClone(state);
  let changes = 0;
  for (const [junction, setting] of required) {
    if (next.switches[junction] !== setting) changes += 1;
    next.switches[junction] = setting;
  }
  if (next.switch_changes_used + changes > next.switch_change_budget) return null;
  next.switch_changes_used += changes;
  for (const train of next.trains) {
    if (train.status !== "ready") continue;
    if (!selected.has(train.id)) {
      train.waits += 1;
      continue;
    }
    train.position += 1;
    if (train.position >= train.route.length) {
      train.status = "delivered";
      train.delivered_tick = state.tick;
    }
  }
  next.tick += 1;
  for (const train of next.trains) {
    if (train.status === "scheduled" && train.release_tick <= next.tick) {
      train.status = "ready";
    }
  }
  return next;
}

function actionsFor(state: SimState): Array<{ clear: string[]; next: SimState }> {
  const ready = state.trains.filter((train) => train.status === "ready");
  const actions: Array<{ clear: string[]; next: SimState }> = [];
  for (let mask = 0; mask < 2 ** ready.length; mask += 1) {
    const clear: string[] = [];
    for (let index = 0; index < ready.length; index += 1) {
      if (mask & (2 ** index)) clear.push(ready[index].id);
    }
    const next = tryAction(state, clear);
    if (next) actions.push({ clear, next });
  }
  return actions;
}

function valueOf(state: SimState): number {
  let value = -state.switch_changes_used * 30;
  for (const train of state.trains) {
    value -= train.waits * train.priority * 180;
    if (train.status === "delivered") {
      value += 100300 + train.priority * 40;
      if (Number.isInteger(train.delivered_tick)) {
        if (train.delivered_tick! <= train.deadline) value += train.priority * 80;
        else value -= (train.delivered_tick! - train.deadline) * train.priority * 10;
      }
      continue;
    }
    const progress = train.position + 1;
    const remaining = train.route.length - progress + 1;
    value += progress * train.priority * 1200;
    const slack = train.deadline - (state.tick + remaining - 1);
    if (slack < 0) value += slack * train.priority * 2500;
    else value -= Math.min(slack, 4) * 15;
  }
  return value;
}

function stateKey(state: SimState): string {
  return JSON.stringify([
    state.tick,
    state.switch_changes_used,
    state.switches,
    state.trains.map((train) => [
      train.id,
      train.position,
      train.status,
      train.waits,
      train.delivered_tick ?? null,
    ]),
  ]);
}

interface SearchNode {
  state: SimState;
  first: string[] | null;
}

export function dispatchTick(observation: Observation): Dispatch {
  const deadline = Date.now() + TIME_CAP_MS;
  let frontier: SearchNode[] = [
    { state: structuredClone(observation) as SimState, first: null },
  ];
  const horizon = observation.max_ticks - observation.tick;
  let completed: SearchNode[] = [];
  for (let depth = 0; depth < horizon; depth += 1) {
    if (Date.now() > deadline) break;
    const candidates = new Map<string, SearchNode>();
    for (const node of frontier) {
      for (const action of actionsFor(node.state)) {
        const candidate = { state: action.next, first: node.first ?? action.clear };
        const key = stateKey(candidate.state);
        const prior = candidates.get(key);
        if (!prior || valueOf(candidate.state) > valueOf(prior.state)) {
          candidates.set(key, candidate);
        }
      }
    }
    frontier = [...candidates.values()]
      .sort((left, right) => valueOf(right.state) - valueOf(left.state))
      .slice(0, BEAM_WIDTH);
    if (frontier.length === 0) break;
    completed = frontier.filter((node) =>
      node.state.trains.every((train) => train.status === "delivered"),
    );
    if (completed.length > 0) break;
  }
  const choices = completed.length > 0 ? completed : frontier;
  choices.sort((left, right) => valueOf(right.state) - valueOf(left.state));
  return {
    type: "dispatch",
    tick: observation.tick,
    clear: choices[0]?.first ?? [],
  };
}
