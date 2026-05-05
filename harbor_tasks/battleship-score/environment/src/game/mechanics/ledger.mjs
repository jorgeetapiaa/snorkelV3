import { SCORING_RULES } from "../levels.mjs";

export function buildShipState(placements) {
  return placements.map((placement) => ({
    ship_id: placement.ship_id,
    length: placement.length,
    cells: placement.cells.map((c) => [...c]),
    hits: 0,
    sunk: false,
    sunk_round: null,
  }));
}

export function buildOccupancy(shipStates) {
  const map = new Map();
  for (const ship of shipStates) {
    for (const [r, c] of ship.cells) {
      map.set(`${r},${c}`, ship);
    }
  }
  return map;
}

export function untouchedShipCells(shipStates) {
  let count = 0;
  for (const ship of shipStates) {
    if (ship.sunk) continue;
    count += ship.length - ship.hits;
  }
  return count;
}

export function aliveShipCount(shipStates) {
  return shipStates.filter((ship) => !ship.sunk).length;
}

export function sunkShipCount(shipStates) {
  return shipStates.filter((ship) => ship.sunk).length;
}

export function totalHits(shipStates) {
  return shipStates.reduce((acc, ship) => acc + ship.hits, 0);
}

export function ledgerSummary(state) {
  const ships = state.shipStates ?? [];
  return {
    ships_status: ships.map((ship) => ({
      ship_id: ship.ship_id,
      length: ship.length,
      hits: ship.hits,
      sunk: ship.sunk,
      sunk_round: ship.sunk_round,
    })),
    hits: totalHits(ships),
    sinks: sunkShipCount(ships),
    alive: aliveShipCount(ships),
    shots_resolved: state.shots_resolved ?? 0,
    score_breakdown: state.score_breakdown ?? null,
  };
}

export { SCORING_RULES };
