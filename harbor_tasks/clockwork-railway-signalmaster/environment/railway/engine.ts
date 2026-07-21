export interface Junction {
  id: string;
  settings: string[];
  initial: string;
}

export interface Transition {
  from: string;
  to: string;
  junction: string | null;
  setting: string | null;
}

export interface Closure {
  block: string;
  start_tick: number;
  end_tick: number;
}

export interface TrainSpec {
  id: string;
  release_tick: number;
  deadline: number;
  priority: number;
  route: string[];
}

export interface Campaign {
  campaign_id: string;
  max_ticks: number;
  switch_change_budget: number;
  minimum_score: number;
  blocks: string[];
  junctions: Junction[];
  transitions: Transition[];
  closures: Closure[];
  trains: TrainSpec[];
}

interface TrainState extends TrainSpec {
  position: number;
  deliveredTick: number | null;
  waits: number;
}

export interface RailwayState {
  campaign: Campaign;
  tick: number;
  switchChanges: number;
  switches: Record<string, string>;
  trains: TrainState[];
}

export interface PublicTrain {
  id: string;
  release_tick: number;
  deadline: number;
  priority: number;
  route: string[];
  position: number;
  current_block: string | null;
  next_block: string | null;
  waits: number;
  status: "scheduled" | "ready" | "delivered";
}

export interface Observation {
  type: "railway_observation";
  tick: number;
  campaign_id: string;
  max_ticks: number;
  switch_change_budget: number;
  switch_changes_used: number;
  minimum_score: number;
  score: number;
  blocks: string[];
  junctions: Junction[];
  transitions: Transition[];
  closures: Closure[];
  switches: Record<string, string>;
  trains: PublicTrain[];
}

export interface Dispatch {
  type: "dispatch";
  tick: number;
  clear: string[];
}

function closedObject(
  value: unknown,
  keys: string[],
  label: string,
): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has invalid keys`);
  }
  return value as Record<string, unknown>;
}

function integer(value: unknown, minimum: number, label: string): number {
  if (!Number.isInteger(value) || (value as number) < minimum) {
    throw new Error(`${label} must be an integer of at least ${minimum}`);
  }
  return value as number;
}

export function validateCampaign(raw: unknown): Campaign {
  const value = closedObject(
    raw,
    [
      "campaign_id",
      "max_ticks",
      "switch_change_budget",
      "minimum_score",
      "blocks",
      "junctions",
      "transitions",
      "closures",
      "trains",
    ],
    "campaign",
  );
  if (typeof value.campaign_id !== "string" || !value.campaign_id) {
    throw new Error("campaign_id must be a nonempty string");
  }
  integer(value.max_ticks, 1, "max_ticks");
  integer(value.switch_change_budget, 0, "switch_change_budget");
  integer(value.minimum_score, 0, "minimum_score");
  if (
    !Array.isArray(value.blocks) ||
    !Array.isArray(value.junctions) ||
    !Array.isArray(value.transitions) ||
    !Array.isArray(value.closures) ||
    !Array.isArray(value.trains)
  ) {
    throw new Error("campaign collections must be arrays");
  }
  const campaign = structuredClone(value) as unknown as Campaign;
  const blocks = new Set(campaign.blocks);
  if (blocks.size !== campaign.blocks.length || blocks.size === 0) {
    throw new Error("blocks must be unique");
  }
  const transitions = new Set(
    campaign.transitions.map((edge) => `${edge.from}\u0000${edge.to}`),
  );
  for (const train of campaign.trains) {
    integer(train.release_tick, 0, `${train.id}.release_tick`);
    integer(train.deadline, train.release_tick, `${train.id}.deadline`);
    integer(train.priority, 1, `${train.id}.priority`);
    if (!train.route.length || !train.route.every((block) => blocks.has(block))) {
      throw new Error(`${train.id} has an invalid route`);
    }
    for (let index = 0; index + 1 < train.route.length; index += 1) {
      if (!transitions.has(`${train.route[index]}\u0000${train.route[index + 1]}`)) {
        throw new Error(`${train.id} uses a missing transition`);
      }
    }
  }
  return campaign;
}

export function createState(rawCampaign: unknown): RailwayState {
  const campaign = validateCampaign(rawCampaign);
  return {
    campaign,
    tick: 0,
    switchChanges: 0,
    switches: Object.fromEntries(
      campaign.junctions.map((junction) => [junction.id, junction.initial]),
    ),
    trains: campaign.trains.map((train) => ({
      ...structuredClone(train),
      position: -1,
      deliveredTick: null,
      waits: 0,
    })),
  };
}

function isClosed(campaign: Campaign, block: string, tick: number): boolean {
  return campaign.closures.some(
    (closure) =>
      closure.block === block &&
      closure.start_tick <= tick &&
      tick <= closure.end_tick,
  );
}

function scoreState(state: RailwayState): number {
  let score = -state.switchChanges * 3;
  for (const train of state.trains) {
    score -= train.waits * train.priority * 2;
    if (train.deliveredTick === null) continue;
    score += 300 + train.priority * 40;
    if (train.deliveredTick <= train.deadline) {
      score += train.priority * 80;
    } else {
      score -= (train.deliveredTick - train.deadline) * train.priority * 10;
    }
  }
  return score;
}

function publicTrain(train: TrainState, tick: number): PublicTrain {
  const waiting = train.deliveredTick === null && tick >= train.release_tick;
  const current =
    train.position >= 0 && train.position < train.route.length
      ? train.route[train.position]
      : null;
  const next =
    train.position + 1 < train.route.length
      ? train.route[train.position + 1]
      : null;
  return {
    id: train.id,
    release_tick: train.release_tick,
    deadline: train.deadline,
    priority: train.priority,
    route: [...train.route],
    position: train.position,
    current_block: current,
    next_block: next,
    waits: train.waits,
    status:
      train.deliveredTick !== null
        ? "delivered"
        : waiting
          ? "ready"
          : "scheduled",
  };
}

export function observationFor(state: RailwayState): Readonly<Observation> {
  return Object.freeze({
    type: "railway_observation",
    tick: state.tick,
    campaign_id: state.campaign.campaign_id,
    max_ticks: state.campaign.max_ticks,
    switch_change_budget: state.campaign.switch_change_budget,
    switch_changes_used: state.switchChanges,
    minimum_score: state.campaign.minimum_score,
    score: scoreState(state),
    blocks: [...state.campaign.blocks],
    junctions: structuredClone(state.campaign.junctions),
    transitions: structuredClone(state.campaign.transitions),
    closures: structuredClone(state.campaign.closures),
    switches: { ...state.switches },
    trains: state.trains.map((train) => publicTrain(train, state.tick)),
  });
}

export function applyDispatch(state: RailwayState, rawAction: unknown): void {
  const value = closedObject(rawAction, ["type", "tick", "clear"], "dispatch");
  if (
    value.type !== "dispatch" ||
    value.tick !== state.tick ||
    !Array.isArray(value.clear)
  ) {
    throw new Error("dispatch type, tick, or clear list is invalid");
  }
  const clear = value.clear as unknown[];
  if (
    new Set(clear).size !== clear.length ||
    !clear.every((id) => typeof id === "string")
  ) {
    throw new Error("clear must contain unique train ids");
  }
  const selected = clear as string[];
  const byId = new Map(state.trains.map((train) => [train.id, train]));
  const moving = new Map<
    string,
    { train: TrainState; current: string | null; target: string | null }
  >();
  for (const id of selected) {
    const train = byId.get(id);
    if (!train || train.deliveredTick !== null || train.release_tick > state.tick) {
      throw new Error(`train ${id} is not ready`);
    }
    moving.set(id, {
      train,
      current: train.position >= 0 ? train.route[train.position] : null,
      target:
        train.position + 1 < train.route.length
          ? train.route[train.position + 1]
          : null,
    });
  }

  const targets = new Map<string, string>();
  for (const [id, movement] of moving) {
    if (movement.target === null) continue;
    if (isClosed(state.campaign, movement.target, state.tick)) {
      throw new Error(`train ${id} enters a closed block`);
    }
    if (targets.has(movement.target)) {
      throw new Error("two trains enter one block");
    }
    targets.set(movement.target, id);
  }

  const occupants = new Map<string, string>();
  for (const train of state.trains) {
    if (train.deliveredTick === null && train.position >= 0) {
      occupants.set(train.route[train.position], train.id);
    }
  }
  for (const movement of moving.values()) {
    if (movement.target === null) continue;
    const occupant = occupants.get(movement.target);
    if (occupant && !moving.has(occupant)) {
      throw new Error("train enters an occupied block");
    }
    const other = occupant ? moving.get(occupant) : undefined;
    if (other?.target === movement.current) {
      throw new Error("trains attempt a head-on swap");
    }
  }

  const required = new Map<string, string>();
  for (const movement of moving.values()) {
    if (movement.current === null || movement.target === null) continue;
    const transition = state.campaign.transitions.find(
      (edge) =>
        edge.from === movement.current && edge.to === movement.target,
    );
    if (!transition) throw new Error("train uses an unknown transition");
    if (transition.junction === null || transition.setting === null) continue;
    const previous = required.get(transition.junction);
    if (previous && previous !== transition.setting) {
      throw new Error("dispatch requests conflicting junction settings");
    }
    required.set(transition.junction, transition.setting);
  }

  let changes = 0;
  for (const [junction, setting] of required) {
    if (state.switches[junction] !== setting) changes += 1;
  }
  if (state.switchChanges + changes > state.campaign.switch_change_budget) {
    throw new Error("dispatch exceeds switch_change_budget");
  }
  for (const [junction, setting] of required) state.switches[junction] = setting;
  state.switchChanges += changes;

  for (const train of state.trains) {
    if (train.deliveredTick !== null || train.release_tick > state.tick) continue;
    if (!moving.has(train.id)) {
      train.waits += 1;
      continue;
    }
    train.position += 1;
    if (train.position >= train.route.length) train.deliveredTick = state.tick;
  }
  state.tick += 1;
}

export function campaignResult(state: RailwayState) {
  const complete = state.trains.every((train) => train.deliveredTick !== null);
  return {
    status: complete ? "complete" : "running",
    end_reason: complete ? "timetable_cleared" : null,
    campaign_id: state.campaign.campaign_id,
    tick: state.tick,
    delivered: state.trains.filter((train) => train.deliveredTick !== null).length,
    trains_total: state.trains.length,
    switch_changes: state.switchChanges,
    score: scoreState(state),
  };
}
