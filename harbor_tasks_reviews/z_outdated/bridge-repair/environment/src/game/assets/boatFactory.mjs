export function createBoats(cfg) {
  return Array.from({ length: cfg.boatCount }, (_, index) => ({
    id: `boat_${String(index + 1).padStart(2, "0")}`,
    node_id: "depot",
    cargo: [],
    capacity: cfg.capacity,
    destination: null,
    remaining_travel: 0,
    completed_moves: 0,
  }));
}
