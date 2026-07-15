function feasibleCargo(weights, capacity) {
  const result = [];
  function extend(index, remaining, prefix) {
    if (index === weights.length) {
      result.push([...prefix]);
      return;
    }
    for (let quantity = 0; quantity <= Math.floor(remaining / weights[index]); quantity += 1) {
      prefix.push(quantity);
      extend(index + 1, remaining - quantity * weights[index], prefix);
      prefix.pop();
    }
  }
  extend(0, capacity, []);
  return result;
}

function simpleRoutes(origin, destination, maxLegs, roads) {
  const adjacency = new Map();
  for (const road of roads) {
    if (!adjacency.has(road.from)) adjacency.set(road.from, []);
    adjacency.get(road.from).push(road.to);
  }
  const routes = [];
  function visit(path) {
    const current = path.at(-1);
    if (current === destination) {
      routes.push([...path]);
      return;
    }
    if (path.length - 1 === maxLegs) return;
    for (const target of adjacency.get(current) ?? []) {
      if (!path.includes(target)) visit([...path, target]);
    }
  }
  visit([origin]);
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
    moves.push({ action: "sell", town, good: goods[index], quantity });
  }
  for (let index = 0; index < goods.length; index += 1) {
    const quantity = newCargo[index] - oldCargo[index];
    if (quantity <= 0) continue;
    const ask = market[goods[index]]?.ask;
    if (!Number.isInteger(ask) || quantity * ask > balance) return null;
    balance -= quantity * ask;
    moves.push({ action: "buy", town, good: goods[index], quantity });
  }
  return { coins: balance, moves };
}

function playRoute(route, season, goods, cargoVectors, markets, roads) {
  const empty = goods.map(() => 0);
  let states = new Map([[JSON.stringify(empty), { cargo: empty, coins: season.starting_coins, moves: [] }]]);
  for (let routeIndex = 0; routeIndex < route.length; routeIndex += 1) {
    const town = route[routeIndex];
    const atDestination = routeIndex === route.length - 1;
    const choices = atDestination ? [empty] : cargoVectors;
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
    if (atDestination) return traded.get(JSON.stringify(empty)) ?? null;

    const target = route[routeIndex + 1];
    const toll = roads.get(`${town}\u0000${target}`);
    states = new Map();
    for (const [key, state] of traded) {
      if (state.coins < toll) continue;
      states.set(key, {
        cargo: state.cargo,
        coins: state.coins - toll,
        moves: [
          ...state.moves,
          { action: "travel", from: town, to: target, toll_paid: toll },
        ],
      });
    }
    if (states.size === 0) return null;
  }
  return null;
}

function playSeason(season) {
  const goods = season.goods.map((good) => good.id);
  const weights = season.goods.map((good) => good.weight);
  const markets = new Map(season.towns.map((town) => [town.id, town.market]));
  const roads = new Map(season.roads.map((road) => [`${road.from}\u0000${road.to}`, road.toll]));
  const routes = simpleRoutes(season.origin, season.destination, season.max_legs, season.roads);
  const cargoVectors = feasibleCargo(weights, season.cargo_capacity);
  let best = null;
  for (const route of routes) {
    const result = playRoute(route, season, goods, cargoVectors, markets, roads);
    if (result && (!best || result.coins > best.result.coins)) best = { route, result };
  }
  if (!best) throw new Error("no winning route reaches the destination");
  return {
    schema_version: 1,
    scenario_id: season.scenario_id,
    transactions: best.result.moves,
    summary: {
      final_town: season.destination,
      legs_used: best.route.length - 1,
      final_coins: best.result.coins,
    },
  };
}

let input = "";
for await (const chunk of process.stdin) input += chunk;
try {
  process.stdout.write(`${JSON.stringify(playSeason(JSON.parse(input)))}\n`);
} catch (error) {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
}
