import { addReport } from "./events.mjs";

export function cargoLocationKey(location) {
  if (!location) return "missing";
  if (location.kind === "boat") return `boat:${location.boat_id}`;
  return `node:${location.node_id}`;
}

export function findCargo(game, cargoId) {
  return game.cargoById.get(cargoId) ?? null;
}

export function cargoAtNode(game, nodeId) {
  return [...game.cargoById.values()].filter(
    (cargo) => !cargo.consumed && cargo.location.kind === "node" && cargo.location.node_id === nodeId,
  );
}

export function loadCargo(game, boat, cargoId) {
  const cargo = findCargo(game, cargoId);
  if (!cargo || cargo.consumed) return false;
  if (boat.cargo.length >= boat.capacity) return false;
  if (cargo.location.kind !== "node" || cargo.location.node_id !== boat.node_id) return false;
  if (cargo.type === "crew" && cargo.working_bridge_id) return false;
  cargo.location = { kind: "boat", boat_id: boat.id };
  boat.cargo.push(cargo.id);
  addReport(game, { event: "load", boat_id: boat.id, cargo_id: cargo.id, cargo_type: cargo.type });
  return true;
}

export function unloadCargo(game, boat, cargoId) {
  const cargo = findCargo(game, cargoId);
  if (!cargo || cargo.location.kind !== "boat" || cargo.location.boat_id !== boat.id) return false;
  boat.cargo = boat.cargo.filter((id) => id !== cargo.id);
  cargo.location = { kind: "node", node_id: boat.node_id };
  addReport(game, { event: "unload", boat_id: boat.id, cargo_id: cargo.id, cargo_type: cargo.type });
  return true;
}
