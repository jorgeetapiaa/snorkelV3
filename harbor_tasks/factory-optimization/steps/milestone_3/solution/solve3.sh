#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"

cat > "$APP_DIR/solver3.mjs" <<'JS'
import { FactoryOptimizationGame } from "/app/src/game/index.mjs";

const baseUrl = process.argv[2] || process.env.TASK_BASE_URL;
if (!baseUrl) throw new Error("Usage: node /app/solver3.mjs <base_url>");

async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["content-type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`${baseUrl}${path}`, options);
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path} ${response.status}: ${text}`);
  return JSON.parse(text);
}

function allowedRates(node) {
  const rates = [0];
  for (let value = node.min_rate; value <= node.max_rate; value += 1) rates.push(value);
  return rates;
}

function buildBalancedPlan(state, productRates) {
  const rates = {};
  const nodes = [...state.catalog.resources, ...state.catalog.machines, ...state.catalog.products];
  for (const node of nodes) rates[node.id] = 0;

  const resourceByItem = new Map(state.catalog.resources.map((resource) => [resource.item, resource]));
  const machineByItem = new Map(state.catalog.machines.map((machine) => [machine.item, machine]));

  function requireItem(item, qty) {
    const machine = machineByItem.get(item);
    if (machine) {
      rates[machine.id] += qty;
      for (const [child, amount] of Object.entries(machine.recipe)) requireItem(child, qty * amount);
      return;
    }
    const resource = resourceByItem.get(item);
    if (!resource) throw new Error(`no producer for item ${item}`);
    rates[resource.id] += qty;
  }

  for (const product of state.catalog.products) {
    const rate = productRates[product.id] || 0;
    rates[product.id] = rate;
    for (const [item, qty] of Object.entries(product.recipe)) requireItem(item, rate * qty);
  }

  for (const node of nodes) {
    const value = rates[node.id];
    if (!Number.isInteger(value) || value > node.max_rate || (value > 0 && value < node.min_rate)) return null;
  }
  return { rates };
}

function enumerateProducts(products, visit, index = 0, chosen = {}) {
  if (index === products.length) {
    visit({ ...chosen });
    return;
  }
  const product = products[index];
  for (const rate of allowedRates(product)) {
    chosen[product.id] = rate;
    enumerateProducts(products, visit, index + 1, chosen);
  }
}

function scorePlan(state, plan) {
  try {
    return new FactoryOptimizationGame(state.seed, state.level, () => ({})).submitPlan(plan).score;
  } catch {
    return -Infinity;
  }
}

async function solve() {
  const state = await request("GET", "/state");
  let bestPlan = null;
  let bestScore = -Infinity;

  enumerateProducts(state.catalog.products, (productRates) => {
    const plan = buildBalancedPlan(state, productRates);
    if (!plan) return;
    const score = scorePlan(state, plan);
    if (score > bestScore) {
      bestScore = score;
      bestPlan = plan;
    }
  });

  if (!bestPlan) throw new Error("no feasible factory plan found");
  console.log(`solver3.mjs: seed=${state.seed} level=${state.level} predicted_score=${bestScore}`);
  const result = await request("POST", "/plan", bestPlan);
  console.log(`Factory Optimization level ${result.level} final score=${result.score} net_per_hour=${result.economics.net_per_hour}`);
}

solve().catch((error) => { console.error(error); process.exit(1); });
JS

chmod +x "$APP_DIR/solver3.mjs" 2>/dev/null || true
