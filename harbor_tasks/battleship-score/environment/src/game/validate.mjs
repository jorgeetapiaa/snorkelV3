import { badRequest } from "../http/errors.mjs";
import { ORIENTATIONS, shipCells } from "./world/ships.mjs";

export function validateSeedPayload(payload) {
  const seed = Number(payload?.seed);
  if (!Number.isInteger(seed) || seed < 0) {
    throw badRequest("seed must be a nonnegative integer");
  }
  return seed;
}

function inBounds(world, row, col) {
  return row >= 0 && col >= 0 && row < world.height && col < world.width;
}

export function validatePlanPayload(payload, world) {
  if (!payload || typeof payload !== "object") {
    throw badRequest("plan payload must be an object");
  }
  const raw = payload.placements;
  if (!Array.isArray(raw)) {
    throw badRequest("plan.placements must be an array");
  }

  const fleetMap = new Map(world.fleet.map((entry) => [entry.ship_id, entry]));
  const placedIds = new Set();
  const occupancy = new Map();
  const placements = [];

  for (let i = 0; i < raw.length; i += 1) {
    const entry = raw[i];
    if (!entry || typeof entry !== "object") {
      throw badRequest(`plan.placements[${i}] must be an object`);
    }
    const shipId = entry.ship_id;
    const row = Number(entry.row);
    const col = Number(entry.col);
    const orientation = entry.orientation;

    if (!shipId || !fleetMap.has(shipId)) {
      throw badRequest(`plan.placements[${i}].ship_id ${shipId} is not part of the fleet`);
    }
    if (placedIds.has(shipId)) {
      throw badRequest(`plan.placements[${i}].ship_id ${shipId} placed more than once`);
    }
    if (!Number.isInteger(row) || !Number.isInteger(col)) {
      throw badRequest(`plan.placements[${i}] row and col must be integers`);
    }
    if (!ORIENTATIONS.includes(orientation)) {
      throw badRequest(`plan.placements[${i}].orientation must be one of ${ORIENTATIONS.join(", ")}`);
    }

    const length = fleetMap.get(shipId).length;
    const placement = { ship_id: shipId, length, row, col, orientation };
    const cells = shipCells(placement);
    for (const [cr, cc] of cells) {
      if (!inBounds(world, cr, cc)) {
        throw badRequest(`plan.placements[${i}] (${shipId}) extends off the board at (${cr},${cc})`);
      }
      const key = `${cr},${cc}`;
      if (occupancy.has(key)) {
        throw badRequest(`plan.placements[${i}] (${shipId}) overlaps ${occupancy.get(key)} at (${cr},${cc})`);
      }
      occupancy.set(key, shipId);
    }

    placedIds.add(shipId);
    placements.push({ ...placement, cells });
  }

  for (const ship of world.fleet) {
    if (!placedIds.has(ship.ship_id)) {
      throw badRequest(`plan.placements is missing ship_id ${ship.ship_id}`);
    }
  }

  return { placements };
}
