function roundMoney(value) {
  return Math.round((Number(value) + Number.EPSILON) * 100) / 100;
}

function add(map, key, value) {
  map.set(key, roundMoney((map.get(key) || 0) + value));
}

function bottleneck(recipe, inventory) {
  let possible = Infinity;
  for (const [item, qty] of Object.entries(recipe)) {
    possible = Math.min(possible, (inventory.get(item) || 0) / qty);
  }
  return Number.isFinite(possible) ? Math.floor(possible) : 0;
}

function consume(recipe, inventory, units) {
  for (const [item, qty] of Object.entries(recipe)) {
    add(inventory, item, -qty * units);
  }
}

function inventoryObject(inventory) {
  return Object.fromEntries(
    [...inventory.entries()]
      .filter(([, value]) => Math.abs(value) > 0.000001)
      .sort(([a], [b]) => a.localeCompare(b)),
  );
}

export function evaluatePlan(cfg, plan) {
  const rates = plan.rates || {};
  const inventory = new Map();
  const resources = [];
  const machines = [];
  const products = [];
  let resource_cost_per_hour = 0;
  let machine_cost_per_hour = 0;
  let revenue_per_hour = 0;

  for (const resource of cfg.resources) {
    const planned = Number(rates[resource.id] || 0);
    const cost = planned * resource.cost;
    resource_cost_per_hour += cost;
    add(inventory, resource.item, planned);
    resources.push({
      id: resource.id,
      item: resource.item,
      planned_rate: planned,
      supplied_rate: planned,
      cost_per_hour: roundMoney(cost),
    });
  }

  for (const machine of cfg.machines) {
    const planned = Number(rates[machine.id] || 0);
    const actual = Math.min(planned, bottleneck(machine.recipe, inventory));
    consume(machine.recipe, inventory, actual);
    add(inventory, machine.item, actual);
    const cost = planned * machine.cost;
    machine_cost_per_hour += cost;
    machines.push({
      id: machine.id,
      item: machine.item,
      planned_rate: planned,
      actual_rate: actual,
      idle_rate: roundMoney(planned - actual),
      cost_per_hour: roundMoney(cost),
    });
  }

  for (const product of cfg.products) {
    const planned = Number(rates[product.id] || 0);
    const actual = Math.min(planned, bottleneck(product.recipe, inventory));
    consume(product.recipe, inventory, actual);
    const revenue = actual * product.revenue;
    revenue_per_hour += revenue;
    products.push({
      id: product.id,
      planned_rate: planned,
      sold_rate: actual,
      shortfall_rate: roundMoney(planned - actual),
      revenue_per_hour: roundMoney(revenue),
    });
  }

  const leftover_inventory = inventoryObject(inventory);
  const net_per_hour = revenue_per_hour - resource_cost_per_hour - machine_cost_per_hour;
  const net_24h = net_per_hour * cfg.horizon_hours;
  return {
    status: "complete",
    end_reason: "submitted_plan",
    horizon_hours: cfg.horizon_hours,
    revenue_per_hour: roundMoney(revenue_per_hour),
    resource_cost_per_hour: roundMoney(resource_cost_per_hour),
    machine_cost_per_hour: roundMoney(machine_cost_per_hour),
    net_per_hour: roundMoney(net_per_hour),
    net_24h: roundMoney(net_24h),
    resources,
    machines,
    products,
    leftover_inventory,
  };
}
