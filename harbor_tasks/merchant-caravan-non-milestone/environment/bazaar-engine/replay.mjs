function requireKeys(value, keys, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object`);
  }
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has invalid keys`);
  }
  return value;
}

export function replaySeason(season, itinerary) {
  const goods = new Map(season.goods.map((good) => [good.id, good.weight]));
  const towns = new Map(season.towns.map((town) => [town.id, town.market]));
  const roads = new Map(
    season.roads.map((road) => [`${road.from}\u0000${road.to}`, road.toll]),
  );
  requireKeys(
    itinerary,
    ["schema_version", "scenario_id", "transactions", "summary"],
    "itinerary",
  );
  if (itinerary.schema_version !== 1 || itinerary.scenario_id !== season.scenario_id) {
    throw new Error("itinerary does not match this season");
  }

  let current = season.origin;
  let coins = season.starting_coins;
  let legs = 0;
  const cargo = new Map([...goods].map(([id]) => [id, 0]));
  const visited = new Set([current]);

  for (const [index, raw] of itinerary.transactions.entries()) {
    const label = `transactions[${index}]`;
    if (raw.action === "buy" || raw.action === "sell") {
      requireKeys(raw, ["action", "town", "good", "quantity"], label);
      if (raw.town !== current || !goods.has(raw.good) || !Number.isInteger(raw.quantity) || raw.quantity <= 0) {
        throw new Error(`${label} is not a legal trade`);
      }
      const quote = towns.get(current)?.[raw.good]?.[raw.action === "buy" ? "ask" : "bid"];
      if (!Number.isInteger(quote)) throw new Error(`${label} uses an unavailable quote`);
      if (raw.action === "buy") {
        const used = [...cargo].reduce((sum, [id, quantity]) => sum + goods.get(id) * quantity, 0);
        if (used + goods.get(raw.good) * raw.quantity > season.cargo_capacity || quote * raw.quantity > coins) {
          throw new Error(`${label} exceeds cargo or coins`);
        }
        coins -= quote * raw.quantity;
        cargo.set(raw.good, cargo.get(raw.good) + raw.quantity);
      } else {
        if (raw.quantity > cargo.get(raw.good)) throw new Error(`${label} sells missing cargo`);
        coins += quote * raw.quantity;
        cargo.set(raw.good, cargo.get(raw.good) - raw.quantity);
      }
      continue;
    }
    if (raw.action === "travel") {
      requireKeys(raw, ["action", "from", "to", "toll_paid"], label);
      const key = `${raw.from}\u0000${raw.to}`;
      const toll = roads.get(key);
      if (raw.from !== current || toll === undefined || raw.toll_paid !== toll || toll > coins || visited.has(raw.to)) {
        throw new Error(`${label} is not legal travel`);
      }
      legs += 1;
      if (legs > season.max_legs) throw new Error(`${label} exceeds max_legs`);
      coins -= toll;
      current = raw.to;
      visited.add(current);
      continue;
    }
    throw new Error(`${label} has an unknown action`);
  }

  if (current !== season.destination || [...cargo.values()].some((quantity) => quantity !== 0)) {
    throw new Error("season did not finish at the destination with empty cargo");
  }
  const summary = { final_town: current, legs_used: legs, final_coins: coins };
  if (JSON.stringify(itinerary.summary) !== JSON.stringify(summary)) {
    throw new Error("summary does not match replay");
  }
  return summary;
}
