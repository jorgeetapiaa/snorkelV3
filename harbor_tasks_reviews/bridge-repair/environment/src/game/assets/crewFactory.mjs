export function createInspectors(cfg) {
  return Array.from({ length: cfg.inspectorCount }, (_, index) => ({
    id: `inspector_${String(index + 1).padStart(2, "0")}`,
    type: "inspector",
    location: { kind: "node", node_id: "depot" },
    site_turns: 0,
    assigned_bridge_id: null,
  }));
}

export function createCrews(cfg) {
  return Array.from({ length: cfg.crewCount }, (_, index) => ({
    id: `crew_${String(index + 1).padStart(2, "0")}`,
    type: "crew",
    location: { kind: "node", node_id: "depot" },
    working_bridge_id: null,
    repairs_completed: 0,
  }));
}
