import {
  applyTurn,
  createState,
  frontierResult,
  validateCampaign,
} from "./frontier/engine.mjs";

function adjacent(campaign, left, right) {
  return campaign.edges.some(
    (edge) =>
      (edge[0] === left && edge[1] === right) ||
      (edge[1] === left && edge[0] === right),
  );
}

function neighbors(campaign, id) {
  const result = [];
  for (const edge of campaign.edges) {
    if (edge[0] === id) result.push(edge[1]);
    else if (edge[1] === id) result.push(edge[0]);
  }
  return result;
}

function distanceToOwned(campaign, target, colonies) {
  if (colonies.has(target)) return 0;
  const queue = [[target, 0]];
  const seen = new Set([target]);
  while (queue.length) {
    const [current, distance] = queue.shift();
    for (const next of neighbors(campaign, current)) {
      if (colonies.has(next)) return distance + 1;
      if (!seen.has(next)) {
        seen.add(next);
        queue.push([next, distance + 1]);
      }
    }
  }
  return campaign.patches.length;
}

function cloneState(state) {
  return {
    campaign: state.campaign,
    turn: state.turn,
    colonies: new Map(
      [...state.colonies].map(([id, colony]) => [id, { ...colony }]),
    ),
    fruitScore: state.fruitScore,
    failed: state.failed,
  };
}

function legalOperations(state) {
  const campaign = state.campaign;
  const patches = new Map(campaign.patches.map((patch) => [patch.id, patch]));
  const operations = [];
  for (const [from, source] of state.colonies) {
    for (const to of neighbors(campaign, from)) {
      if (!state.colonies.has(to) && source.biomass > patches.get(to).hardness) {
        operations.push({ type: "grow", from, to });
      }
    }
  }
  for (const [patch, colony] of state.colonies) {
    for (let amount = 1; amount <= Math.min(3, colony.biomass - 1); amount += 1) {
      operations.push({ type: "reinforce", patch, amount });
      operations.push({ type: "fruit", patch, amount });
    }
  }
  return operations;
}

function applyPartial(state, operation) {
  const next = cloneState(state);
  const patches = new Map(next.campaign.patches.map((patch) => [patch.id, patch]));
  if (operation.type === "grow") {
    if (
      !next.colonies.has(operation.from) ||
      next.colonies.has(operation.to) ||
      !adjacent(next.campaign, operation.from, operation.to)
    ) {
      return null;
    }
    const target = patches.get(operation.to);
    const source = next.colonies.get(operation.from);
    if (!target || source.biomass <= target.hardness) return null;
    source.biomass -= target.hardness;
    next.colonies.set(operation.to, { biomass: 1, resilience: 0 });
  } else {
    const colony = next.colonies.get(operation.patch);
    if (!colony || colony.biomass <= operation.amount) return null;
    colony.biomass -= operation.amount;
    if (operation.type === "reinforce") colony.resilience += operation.amount;
    else next.fruitScore += operation.amount * patches.get(operation.patch).fruit_value;
  }
  return next;
}

function stateKey(state) {
  return JSON.stringify([
    state.turn,
    state.fruitScore,
    [...state.colonies]
      .sort(([left], [right]) => left.localeCompare(right))
      .map(([id, colony]) => [id, colony.biomass, colony.resilience]),
  ]);
}

function valueOf(state) {
  if (state.failed) return Number.NEGATIVE_INFINITY;
  const campaign = state.campaign;
  const roots = campaign.required_roots.filter((root) => state.colonies.has(root)).length;
  const missingDistance = campaign.required_roots
    .filter((root) => !state.colonies.has(root))
    .reduce(
      (sum, root) => sum + distanceToOwned(campaign, root, state.colonies),
      0,
    );
  const biomass = [...state.colonies.values()].reduce(
    (sum, colony) => sum + colony.biomass,
    0,
  );
  const resilience = [...state.colonies.values()].reduce(
    (sum, colony) => sum + colony.resilience,
    0,
  );
  const allRoots = roots === campaign.required_roots.length;
  let value =
    roots * 120000 +
    state.colonies.size * 4500 -
    missingDistance * 7000 +
    biomass * 180 +
    resilience * 140 +
    state.fruitScore * (allRoots ? 24 : 3);

  if (state.turn < campaign.turns) {
    const event = campaign.events[state.turn];
    const patches = new Map(campaign.patches.map((patch) => [patch.id, patch]));
    for (const [id, colony] of state.colonies) {
      const patch = patches.get(id);
      const hazard = event.frost + (event.blight.includes(id) ? 3 : 0);
      const margin =
        colony.biomass + patch.nutrient + event.rain + colony.resilience - hazard;
      if (margin <= 0) value -= 80000;
      else if (margin <= 2) value -= (3 - margin) * 8000;
    }
  }
  return value;
}

function turnCandidates(state) {
  const limit = state.campaign.operation_limit;
  let frontier = [{ partial: cloneState(state), operations: [] }];
  const all = [...frontier];
  for (let depth = 0; depth < limit; depth += 1) {
    const nextByKey = new Map();
    for (const node of frontier) {
      for (const operation of legalOperations(node.partial)) {
        const partial = applyPartial(node.partial, operation);
        if (!partial) continue;
        const candidate = {
          partial,
          operations: [...node.operations, operation],
        };
        const key = stateKey(partial);
        const prior = nextByKey.get(key);
        if (!prior || valueOf(candidate.partial) > valueOf(prior.partial)) {
          nextByKey.set(key, candidate);
        }
      }
    }
    frontier = [...nextByKey.values()]
      .sort((left, right) => valueOf(right.partial) - valueOf(left.partial))
      .slice(0, 36);
    all.push(...frontier);
    if (frontier.length === 0) break;
  }

  const resolved = [];
  for (const node of all) {
    const next = cloneState(state);
    try {
      applyTurn(next, { turn: state.turn, operations: node.operations });
      if (!next.failed) resolved.push({ state: next, operations: node.operations });
    } catch {
      // Invalid partial sequences are not candidates.
    }
  }
  const unique = new Map();
  for (const candidate of resolved) {
    const key = stateKey(candidate.state);
    const prior = unique.get(key);
    if (!prior || valueOf(candidate.state) > valueOf(prior.state)) {
      unique.set(key, candidate);
    }
  }
  return [...unique.values()]
    .sort((left, right) => valueOf(right.state) - valueOf(left.state))
    .slice(0, 45);
}

function planCampaign(campaign) {
  let beam = [{ state: createState(campaign), turns: [] }];
  while (beam.length > 0 && beam[0].state.turn < campaign.turns) {
    const next = new Map();
    for (const node of beam) {
      for (const candidate of turnCandidates(node.state)) {
        const entry = {
          state: candidate.state,
          turns: [
            ...node.turns,
            { turn: node.state.turn, operations: candidate.operations },
          ],
        };
        const key = stateKey(entry.state);
        const prior = next.get(key);
        if (!prior || valueOf(entry.state) > valueOf(prior.state)) next.set(key, entry);
      }
    }
    beam = [...next.values()]
      .sort((left, right) => valueOf(right.state) - valueOf(left.state))
      .slice(0, 120);
  }
  const winners = beam
    .filter((node) => frontierResult(node.state).end_reason === "frontier_fruited")
    .sort(
      (left, right) =>
        frontierResult(right.state).score - frontierResult(left.state).score,
    );
  if (winners.length === 0) throw new Error("no winning season plan found");
  return winners[0].turns;
}

export function planSeason(rawCampaign) {
  const campaign = validateCampaign(rawCampaign);
  const turns = planCampaign(campaign);
  return { campaign_id: campaign.campaign_id, turns };
}
