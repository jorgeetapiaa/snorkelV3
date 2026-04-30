import { travelTurns } from "../world/paths.mjs";
import { addReport } from "./events.mjs";

export function advanceTravel(game) {
  for (const boat of game.boats) {
    if (!boat.destination) continue;
    boat.remaining_travel -= 1;
    if (boat.remaining_travel <= 0) {
      boat.node_id = boat.destination;
      boat.destination = null;
      boat.remaining_travel = 0;
      boat.completed_moves += 1;
      addReport(game, { event: "arrive", boat_id: boat.id, node_id: boat.node_id });
    }
  }
}

export function sailBoat(game, boat, toNodeId) {
  if (boat.destination) return false;
  const turns = travelTurns(game.world, boat.node_id, toNodeId);
  if (!turns) return false;
  boat.destination = toNodeId;
  boat.remaining_travel = turns;
  addReport(game, { event: "sail", boat_id: boat.id, from: boat.node_id, to: toNodeId, turns });
  return true;
}
