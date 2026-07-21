function closed(value, keys, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  if (JSON.stringify(Object.keys(value).sort()) !== JSON.stringify([...keys].sort())) {
    throw new Error(`${label} has invalid keys`);
  }
  return value;
}

function positiveInteger(value, label, minimum = 1) {
  if (!Number.isInteger(value) || value < minimum) {
    throw new Error(`${label} must be an integer of at least ${minimum}`);
  }
}

export function validateCampaign(raw) {
  const campaign = closed(
    raw,
    [
      "campaign_id",
      "turns",
      "operation_limit",
      "biomass_cap",
      "required_roots",
      "minimum_score",
      "start",
      "patches",
      "edges",
      "events",
    ],
    "campaign",
  );
  if (typeof campaign.campaign_id !== "string" || !campaign.campaign_id) {
    throw new Error("campaign_id must be a nonempty string");
  }
  positiveInteger(campaign.turns, "turns");
  positiveInteger(campaign.operation_limit, "operation_limit");
  positiveInteger(campaign.biomass_cap, "biomass_cap", 2);
  positiveInteger(campaign.minimum_score, "minimum_score", 0);
  if (!Array.isArray(campaign.patches) || campaign.patches.length < 2) {
    throw new Error("patches must be a nonempty network");
  }
  const patchIds = new Set();
  for (const [index, rawPatch] of campaign.patches.entries()) {
    const patch = closed(rawPatch, ["id", "nutrient", "hardness", "fruit_value"], `patches[${index}]`);
    if (typeof patch.id !== "string" || !patch.id || patchIds.has(patch.id)) {
      throw new Error(`patches[${index}].id must be unique`);
    }
    patchIds.add(patch.id);
    positiveInteger(patch.nutrient, `${patch.id}.nutrient`, 0);
    positiveInteger(patch.hardness, `${patch.id}.hardness`);
    positiveInteger(patch.fruit_value, `${patch.id}.fruit_value`);
  }
  const start = closed(campaign.start, ["patch", "biomass"], "start");
  if (!patchIds.has(start.patch)) throw new Error("start.patch is unknown");
  positiveInteger(start.biomass, "start.biomass");
  if (start.biomass > campaign.biomass_cap) throw new Error("start biomass exceeds cap");
  if (
    !Array.isArray(campaign.required_roots) ||
    campaign.required_roots.length === 0 ||
    new Set(campaign.required_roots).size !== campaign.required_roots.length ||
    !campaign.required_roots.every((id) => patchIds.has(id))
  ) {
    throw new Error("required_roots must contain unique known patches");
  }
  if (!Array.isArray(campaign.edges) || campaign.edges.length === 0) {
    throw new Error("edges must be a nonempty array");
  }
  const edges = new Set();
  for (const [index, edge] of campaign.edges.entries()) {
    if (
      !Array.isArray(edge) ||
      edge.length !== 2 ||
      edge[0] === edge[1] ||
      !patchIds.has(edge[0]) ||
      !patchIds.has(edge[1])
    ) {
      throw new Error(`edges[${index}] is invalid`);
    }
    const key = [edge[0], edge[1]].sort().join("\u0000");
    if (edges.has(key)) throw new Error(`edges[${index}] is duplicated`);
    edges.add(key);
  }
  if (!Array.isArray(campaign.events) || campaign.events.length !== campaign.turns) {
    throw new Error("events must contain exactly turns entries");
  }
  for (const [turn, rawEvent] of campaign.events.entries()) {
    const event = closed(rawEvent, ["rain", "frost", "blight"], `events[${turn}]`);
    positiveInteger(event.rain, `events[${turn}].rain`, 0);
    positiveInteger(event.frost, `events[${turn}].frost`, 0);
    if (
      !Array.isArray(event.blight) ||
      new Set(event.blight).size !== event.blight.length ||
      !event.blight.every((id) => patchIds.has(id))
    ) {
      throw new Error(`events[${turn}].blight is invalid`);
    }
  }
  return structuredClone(campaign);
}

function connected(campaign, colonies) {
  if (!colonies.has(campaign.start.patch)) return new Set();
  const reached = new Set([campaign.start.patch]);
  const queue = [campaign.start.patch];
  while (queue.length) {
    const current = queue.shift();
    for (const edge of campaign.edges) {
      if (!edge.includes(current)) continue;
      const next = edge[0] === current ? edge[1] : edge[0];
      if (colonies.has(next) && !reached.has(next)) {
        reached.add(next);
        queue.push(next);
      }
    }
  }
  return reached;
}

export function createState(rawCampaign) {
  const campaign = validateCampaign(rawCampaign);
  return {
    campaign,
    turn: 0,
    colonies: new Map([[campaign.start.patch, { biomass: campaign.start.biomass, resilience: 0 }]]),
    fruitScore: 0,
    failed: null,
  };
}

function adjacent(campaign, left, right) {
  return campaign.edges.some(
    (edge) => (edge[0] === left && edge[1] === right) || (edge[1] === left && edge[0] === right),
  );
}

function applyOperation(state, rawOperation, index) {
  if (!rawOperation || typeof rawOperation !== "object" || Array.isArray(rawOperation)) {
    throw new Error(`operations[${index}] must be an object`);
  }
  const type = rawOperation.type;
  const patches = new Map(state.campaign.patches.map((patch) => [patch.id, patch]));
  if (type === "grow") {
    const operation = closed(rawOperation, ["type", "from", "to"], `operations[${index}]`);
    const source = state.colonies.get(operation.from);
    const target = patches.get(operation.to);
    if (!source || !target || state.colonies.has(operation.to) || !adjacent(state.campaign, operation.from, operation.to)) {
      throw new Error(`operations[${index}] is not legal growth`);
    }
    if (source.biomass <= target.hardness) throw new Error(`operations[${index}] lacks biomass`);
    source.biomass -= target.hardness;
    state.colonies.set(operation.to, { biomass: 1, resilience: 0 });
    return;
  }
  const operation = closed(rawOperation, ["type", "patch", "amount"], `operations[${index}]`);
  if (!Number.isInteger(operation.amount) || operation.amount < 1 || operation.amount > 3) {
    throw new Error(`operations[${index}].amount must be 1 through 3`);
  }
  const colony = state.colonies.get(operation.patch);
  if (!colony || colony.biomass <= operation.amount) {
    throw new Error(`operations[${index}] uses unavailable biomass`);
  }
  colony.biomass -= operation.amount;
  if (type === "reinforce") {
    colony.resilience += operation.amount;
  } else if (type === "fruit") {
    state.fruitScore += operation.amount * patches.get(operation.patch).fruit_value;
  } else {
    throw new Error(`operations[${index}].type is unknown`);
  }
}

export function applyTurn(state, rawTurn) {
  const turn = closed(rawTurn, ["turn", "operations"], "turn plan");
  if (turn.turn !== state.turn || !Array.isArray(turn.operations)) {
    throw new Error("turn plan has the wrong turn or operations");
  }
  if (turn.operations.length > state.campaign.operation_limit) {
    throw new Error("turn plan exceeds operation_limit");
  }
  turn.operations.forEach((operation, index) => applyOperation(state, operation, index));

  const event = state.campaign.events[state.turn];
  const patchById = new Map(state.campaign.patches.map((patch) => [patch.id, patch]));
  for (const [id, colony] of state.colonies) {
    const patch = patchById.get(id);
    colony.biomass = Math.min(
      state.campaign.biomass_cap,
      colony.biomass + patch.nutrient + event.rain,
    );
    const hazard = event.frost + (event.blight.includes(id) ? 3 : 0);
    const absorbed = Math.min(colony.resilience, hazard);
    colony.resilience -= absorbed;
    colony.biomass -= hazard - absorbed;
  }
  for (const [id, colony] of [...state.colonies]) {
    if (colony.biomass <= 0) state.colonies.delete(id);
  }
  const retained = connected(state.campaign, state.colonies);
  for (const id of [...state.colonies.keys()]) {
    if (!retained.has(id)) state.colonies.delete(id);
  }
  if (!state.colonies.has(state.campaign.start.patch)) state.failed = "heartwood_lost";
  state.turn += 1;
}

export function frontierScore(state) {
  let score = state.fruitScore;
  for (const colony of state.colonies.values()) {
    score += 25 + colony.biomass * 5 + colony.resilience * 8;
  }
  return score;
}

export function frontierResult(state) {
  const rootsHeld = state.campaign.required_roots.filter((id) => state.colonies.has(id));
  const finished = state.turn === state.campaign.turns;
  const won =
    finished &&
    !state.failed &&
    rootsHeld.length === state.campaign.required_roots.length &&
    frontierScore(state) >= state.campaign.minimum_score;
  return {
    status: state.failed ? "failed" : finished ? "complete" : "running",
    end_reason: state.failed ?? (won ? "frontier_fruited" : finished ? "frontier_withered" : null),
    campaign_id: state.campaign.campaign_id,
    turns: state.turn,
    patches_held: state.colonies.size,
    roots_held: rootsHeld.length,
    roots_required: state.campaign.required_roots.length,
    fruit_score: state.fruitScore,
    score: frontierScore(state),
  };
}

export function replayPlan(rawCampaign, rawPlan) {
  const campaign = validateCampaign(rawCampaign);
  const plan = closed(rawPlan, ["campaign_id", "turns"], "plan");
  if (plan.campaign_id !== campaign.campaign_id || !Array.isArray(plan.turns)) {
    throw new Error("plan campaign_id or turns is invalid");
  }
  if (plan.turns.length !== campaign.turns) throw new Error("plan must include every turn");
  const state = createState(campaign);
  for (const turn of plan.turns) {
    if (state.failed) break;
    applyTurn(state, turn);
  }
  return frontierResult(state);
}
