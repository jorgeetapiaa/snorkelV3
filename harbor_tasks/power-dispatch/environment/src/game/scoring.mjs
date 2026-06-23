function roundMoney(value) {
  return Math.round((Number(value) + Number.EPSILON) * 100) / 100;
}

// Score one dispatch schedule over the horizon. The schedule has already been
// validated for integer bounds, ramp-up feasibility, and renewable availability,
// so this only computes the economics: revenue for served demand, generation
// cost, unserved-energy (blackout) penalty, and over-generation (spill) penalty.
export function evaluatePlan(cfg, plan) {
  const schedule = plan.schedule;
  const hours = cfg.horizon_hours;

  let revenueTotal = 0;
  let generationCostTotal = 0;
  let unservedTotal = 0;
  let spillTotal = 0;
  let servedTotal = 0;
  let demandTotal = 0;

  const generatorTotals = new Map();
  for (const generator of cfg.generators) {
    generatorTotals.set(generator.id, { id: generator.id, kind: generator.kind, energy: 0, cost: 0 });
  }

  const hourly = [];
  for (let h = 0; h < hours; h += 1) {
    let supply = 0;
    let hourCost = 0;
    for (const generator of cfg.generators) {
      const output = schedule[generator.id][h];
      supply += output;
      const cost = output * generator.cost;
      hourCost += cost;
      const totals = generatorTotals.get(generator.id);
      totals.energy += output;
      totals.cost += cost;
    }
    const demand = cfg.demand[h];
    const served = Math.min(supply, demand);
    const unserved = Math.max(0, demand - supply);
    const spill = Math.max(0, supply - demand);
    const revenue = served * cfg.energy_price;
    const unservedPenalty = unserved * cfg.voll;
    const spillPenalty = spill * cfg.spill_cost;

    revenueTotal += revenue;
    generationCostTotal += hourCost;
    unservedTotal += unserved;
    spillTotal += spill;
    servedTotal += served;
    demandTotal += demand;

    hourly.push({
      hour: h,
      demand,
      supply,
      served,
      unserved,
      spill,
      generation_cost: roundMoney(hourCost),
      net: roundMoney(revenue - hourCost - unservedPenalty - spillPenalty),
    });
  }

  const penaltyTotal = unservedTotal * cfg.voll + spillTotal * cfg.spill_cost;
  const netTotal = revenueTotal - generationCostTotal - penaltyTotal;

  const generators = cfg.generators.map((generator) => {
    const totals = generatorTotals.get(generator.id);
    return {
      id: generator.id,
      kind: generator.kind,
      energy_total: totals.energy,
      cost_total: roundMoney(totals.cost),
    };
  });

  return {
    status: "complete",
    end_reason: "submitted_plan",
    horizon_hours: hours,
    demand_total: demandTotal,
    served_total: servedTotal,
    unserved_total: unservedTotal,
    spill_total: spillTotal,
    revenue_total: roundMoney(revenueTotal),
    generation_cost_total: roundMoney(generationCostTotal),
    penalty_total: roundMoney(penaltyTotal),
    net_total: roundMoney(netTotal),
    generators,
    hourly,
  };
}
