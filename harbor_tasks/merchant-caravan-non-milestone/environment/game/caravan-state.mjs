import { readFile, readdir } from "node:fs/promises";

export async function loadCampaigns(directory = "/app/campaigns") {
  const files = (await readdir(directory)).filter((name) => name.endsWith(".json")).sort();
  const campaigns = new Map();
  for (const name of files) {
    const campaign = JSON.parse(await readFile(`${directory}/${name}`, "utf8"));
    campaigns.set(campaign.scenario_id, campaign);
  }
  return campaigns;
}

function emptyDesk(campaign) {
  return Object.fromEntries(campaign.goods.map((good) => [good.id, { bought: 0, sold: 0 }]));
}

export function initialState(campaign) {
  return {
    campaign_id: campaign.scenario_id,
    town: campaign.origin,
    coins: campaign.starting_coins,
    cargo: Object.fromEntries(campaign.goods.map((good) => [good.id, 0])),
    visited: [campaign.origin],
    legs: 0,
    desk: emptyDesk(campaign),
  };
}

function requireKeys(value, keys, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has invalid keys`);
  }
}

function cargoWeight(campaign, state) {
  return campaign.goods.reduce((sum, good) => sum + state.cargo[good.id] * good.weight, 0);
}

export function applyMove(campaign, state, move) {
  const goods = new Map(campaign.goods.map((good) => [good.id, good]));
  const towns = new Map(campaign.towns.map((town) => [town.id, town]));
  const step = Number.isInteger(campaign.toll_weight_step) ? campaign.toll_weight_step : 0;

  if (move.action === "buy" || move.action === "sell") {
    requireKeys(move, ["campaign_id", "action", "good", "quantity"], "trade");
    if (
      move.campaign_id !== campaign.scenario_id ||
      !goods.has(move.good) ||
      !Number.isInteger(move.quantity) ||
      move.quantity <= 0
    ) {
      throw new Error("trade has an invalid campaign, good, or quantity");
    }
    const listing = towns.get(state.town).market[move.good];
    const quote = listing?.[move.action === "buy" ? "ask" : "bid"];
    if (!Number.isInteger(quote)) throw new Error("this market does not offer that trade");
    const impact = Number.isInteger(listing.impact) ? listing.impact : 0;
    const desk = state.desk[move.good];
    const quantity = move.quantity;

    if (move.action === "buy") {
      const used = cargoWeight(campaign, state);
      if (used + goods.get(move.good).weight * quantity > campaign.cargo_capacity) {
        throw new Error("the cargo hold is full");
      }
      const cost =
        quantity * quote + impact * (quantity * desk.bought + (quantity * (quantity - 1)) / 2);
      if (cost > state.coins) throw new Error("the caravan lacks coins");
      state.coins -= cost;
      state.cargo[move.good] += quantity;
      desk.bought += quantity;
    } else {
      if (quantity > state.cargo[move.good]) throw new Error("the caravan lacks that cargo");
      const lastUnitPrice = quote - (desk.sold + quantity - 1) * impact;
      if (lastUnitPrice <= 0) throw new Error("the market will not pay for that many");
      const revenue =
        quantity * quote - impact * (quantity * desk.sold + (quantity * (quantity - 1)) / 2);
      state.cargo[move.good] -= quantity;
      state.coins += revenue;
      desk.sold += quantity;
    }
    return;
  }

  if (move.action === "travel") {
    requireKeys(move, ["campaign_id", "action", "to"], "travel");
    if (move.campaign_id !== campaign.scenario_id) throw new Error("travel campaign is wrong");
    const road = campaign.roads.find(
      (candidate) => candidate.from === state.town && candidate.to === move.to,
    );
    if (!road) throw new Error("there is no outgoing road to that town");
    if (state.visited.includes(move.to)) throw new Error("a caravan cannot revisit a town");
    if (state.legs >= campaign.max_legs) throw new Error("the caravan has no legs remaining");
    const toll = road.toll + step * cargoWeight(campaign, state);
    if (state.coins < toll) throw new Error("the caravan cannot pay the toll");
    state.coins -= toll;
    state.town = move.to;
    state.visited.push(move.to);
    state.legs += 1;
    state.desk = emptyDesk(campaign);
    return;
  }
  throw new Error("unknown caravan action");
}

export function replayMoves(campaign, moves) {
  const state = initialState(campaign);
  for (const move of moves) applyMove(campaign, state, move);
  return state;
}

export function completed(campaign, state) {
  return (
    state.town === campaign.destination &&
    Object.values(state.cargo).every((quantity) => quantity === 0) &&
    state.coins >= campaign.minimum_final_coins
  );
}
