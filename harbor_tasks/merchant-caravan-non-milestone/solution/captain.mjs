import { readdir, readFile } from "node:fs/promises";
import { spawnSync } from "node:child_process";

function cargoVectors(weights, capacity) {
  const result = [];
  function extend(index, remaining, prefix) {
    if (index === weights.length) {
      result.push([...prefix]);
      return;
    }
    for (let quantity = 0; quantity <= Math.floor(remaining / weights[index]); quantity += 1) {
      extend(index + 1, remaining - quantity * weights[index], [...prefix, quantity]);
    }
  }
  extend(0, capacity, []);
  return result;
}

function routesFor(campaign) {
  const adjacency = new Map();
  for (const road of campaign.roads) {
    if (!adjacency.has(road.from)) adjacency.set(road.from, []);
    adjacency.get(road.from).push(road.to);
  }
  const routes = [];
  function visit(path) {
    const current = path.at(-1);
    if (current === campaign.destination) {
      routes.push([...path]);
      return;
    }
    if (path.length - 1 === campaign.max_legs) return;
    for (const next of adjacency.get(current) ?? []) {
      if (!path.includes(next)) visit([...path, next]);
    }
  }
  visit([campaign.origin]);
  return routes;
}

function rebalance(town, goods, market, oldCargo, newCargo, coins) {
  let balance = coins;
  const moves = [];
  for (let index = 0; index < goods.length; index += 1) {
    const quantity = oldCargo[index] - newCargo[index];
    if (quantity <= 0) continue;
    const bid = market[goods[index]]?.bid;
    if (!Number.isInteger(bid)) return null;
    balance += quantity * bid;
    moves.push({ action: "sell", good: goods[index], quantity });
  }
  for (let index = 0; index < goods.length; index += 1) {
    const quantity = newCargo[index] - oldCargo[index];
    if (quantity <= 0) continue;
    const ask = market[goods[index]]?.ask;
    if (!Number.isInteger(ask) || quantity * ask > balance) return null;
    balance -= quantity * ask;
    moves.push({ action: "buy", good: goods[index], quantity });
  }
  return { coins: balance, moves };
}

function playRoute(route, campaign, goods, vectors, markets, roads) {
  const empty = goods.map(() => 0);
  let states = new Map([[JSON.stringify(empty), { cargo: empty, coins: campaign.starting_coins, moves: [] }]]);
  for (let routeIndex = 0; routeIndex < route.length; routeIndex += 1) {
    const town = route[routeIndex];
    const final = routeIndex === route.length - 1;
    const choices = final ? [empty] : vectors;
    const traded = new Map();
    for (const state of states.values()) {
      for (const cargo of choices) {
        const result = rebalance(town, goods, markets.get(town), state.cargo, cargo, state.coins);
        if (!result) continue;
        const key = JSON.stringify(cargo);
        const candidate = {
          cargo,
          coins: result.coins,
          moves: [...state.moves, ...result.moves],
        };
        if (!traded.has(key) || candidate.coins > traded.get(key).coins) traded.set(key, candidate);
      }
    }
    if (final) return traded.get(JSON.stringify(empty)) ?? null;
    const target = route[routeIndex + 1];
    const toll = roads.get(`${town}\u0000${target}`);
    states = new Map();
    for (const [key, state] of traded) {
      if (state.coins >= toll) {
        states.set(key, {
          cargo: state.cargo,
          coins: state.coins - toll,
          moves: [...state.moves, { action: "travel", to: target }],
        });
      }
    }
  }
  return null;
}

function bestMoves(campaign) {
  const goods = campaign.goods.map((good) => good.id);
  const vectors = cargoVectors(
    campaign.goods.map((good) => good.weight),
    campaign.cargo_capacity,
  );
  const markets = new Map(campaign.towns.map((town) => [town.id, town.market]));
  const roads = new Map(campaign.roads.map((road) => [`${road.from}\u0000${road.to}`, road.toll]));
  let best = null;
  for (const route of routesFor(campaign)) {
    const result = playRoute(route, campaign, goods, vectors, markets, roads);
    if (result && (!best || result.coins > best.coins)) best = result;
  }
  if (!best || best.coins < campaign.minimum_final_coins) {
    throw new Error(`no winning route for ${campaign.scenario_id}`);
  }
  return best.moves;
}

function play(command) {
  const result = spawnSync("node", ["/app/bin/caravan", ...command], {
    encoding: "utf8",
  });
  if (result.status !== 0) throw new Error(result.stderr || `caravan command failed: ${command.join(" ")}`);
}

for (const filename of (await readdir("/app/campaigns")).filter((name) => name.endsWith(".json")).sort()) {
  const campaign = JSON.parse(await readFile(`/app/campaigns/${filename}`, "utf8"));
  play(["reset", campaign.scenario_id]);
  for (const move of bestMoves(campaign)) {
    if (move.action === "travel") play(["travel", campaign.scenario_id, move.to]);
    else play([move.action, campaign.scenario_id, move.good, String(move.quantity)]);
  }
}
