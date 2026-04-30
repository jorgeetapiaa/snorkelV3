import { badRequest } from "../http/errors.mjs";
import { CAT_BY_ID, DIRECTIONS } from "./world/catNames.mjs";
import { COMMAND_COSTS, COMMAND_TYPES } from "./world/tiles.mjs";

export function validateSeedPayload(payload) {
  const seed = Number(payload?.seed);
  if (!Number.isInteger(seed) || seed < 0) {
    throw badRequest("seed must be a nonnegative integer");
  }
  return seed;
}

export function validatePlanPayload(payload, world, levelCfg) {
  if (!payload || typeof payload !== "object") {
    throw badRequest("plan payload must be an object");
  }
  const initial = payload.initial_directions ?? payload.directions;
  if (!initial || typeof initial !== "object") {
    throw badRequest("plan.initial_directions must be an object keyed by cat id");
  }
  const directions = {};
  for (const cat of world.cats) {
    const dir = initial[cat.id];
    if (!DIRECTIONS.includes(dir)) {
      throw badRequest(`plan.initial_directions.${cat.id} must be one of ${DIRECTIONS.join(", ")}`);
    }
    directions[cat.id] = dir;
  }

  const rawCommands = payload.commands;
  if (!Array.isArray(rawCommands)) {
    throw badRequest("plan.commands must be an array");
  }
  const buildingMap = new Map(world.buildings.map((b) => [b.building_id, b]));
  const seen = new Set();
  let totalCost = 0;
  const commands = [];
  for (let i = 0; i < rawCommands.length; i += 1) {
    const entry = rawCommands[i];
    if (!entry || typeof entry !== "object") {
      throw badRequest(`plan.commands[${i}] must be an object`);
    }
    const buildingId = entry.building_id;
    const floor = Number(entry.floor);
    const command = entry.command;
    if (!buildingId || !buildingMap.has(buildingId)) {
      throw badRequest(`plan.commands[${i}].building_id ${buildingId} does not exist`);
    }
    const building = buildingMap.get(buildingId);
    if (!Number.isInteger(floor) || floor < 0 || floor >= building.total_floors) {
      throw badRequest(`plan.commands[${i}].floor must be in [0, ${building.total_floors - 1}] for building ${buildingId}`);
    }
    if (!COMMAND_TYPES.includes(command)) {
      throw badRequest(`plan.commands[${i}].command must be one of ${COMMAND_TYPES.join(", ")}`);
    }
    const slotKey = `${buildingId}:${floor}`;
    if (seen.has(slotKey)) {
      throw badRequest(`plan.commands[${i}] duplicate slot ${slotKey}; only one command per (building, floor)`);
    }
    seen.add(slotKey);
    totalCost += COMMAND_COSTS[command];
    commands.push({ building_id: buildingId, floor, command });
  }
  if (totalCost > levelCfg.budget) {
    throw badRequest(`plan total cost ${totalCost} exceeds budget ${levelCfg.budget}`);
  }
  return { directions, commands, totalCost };
}

export { CAT_BY_ID };
