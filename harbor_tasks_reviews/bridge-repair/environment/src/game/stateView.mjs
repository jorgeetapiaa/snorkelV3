import { computeLedger, computeScore } from "./scoring.mjs";
import { regionHealth } from "./mechanics/regions.mjs";

function cargoView(cargo, turn) {
  return {
    id: cargo.id,
    type: cargo.type,
    location: cargo.location,
    status: cargo.consumed ? "consumed" : cargo.working_bridge_id ? "working" : "available",
    site_turns: cargo.type === "inspector" ? cargo.site_turns : undefined,
    working_bridge_id: cargo.type === "crew" ? cargo.working_bridge_id : undefined,
    repairs_completed: cargo.type === "crew" ? cargo.repairs_completed : undefined,
    inspection_age:
      cargo.type === "inspector" && cargo.assigned_bridge_id ? Math.max(0, turn - (cargo.site_turns ? turn : 0)) : undefined,
  };
}

function bridgeView(game, bridge) {
  const cargoHere = [...game.cargoById.values()].filter(
    (cargo) => !cargo.consumed && cargo.location.kind === "node" && cargo.location.node_id === bridge.node_id,
  );
  return {
    id: bridge.id,
    name: bridge.name,
    node_id: bridge.node_id,
    region_id: bridge.region_id,
    last_inspection: bridge.lastInspection
      ? {
          turn: bridge.lastInspection.turn,
          age: game.turn - bridge.lastInspection.turn,
          quality: bridge.lastInspection.quality,
          inspector_id: bridge.lastInspection.inspector_id,
        }
      : null,
    visible_condition: bridge.lastInspection
      ? bridge.lastInspection.quality < 45
        ? "critical"
        : bridge.lastInspection.quality < 62
          ? "poor"
          : bridge.lastInspection.quality < 78
            ? "fair"
            : "good"
      : "unknown",
    inspector_ids: cargoHere.filter((cargo) => cargo.type === "inspector").map((cargo) => cargo.id),
    crew_ids: cargoHere.filter((cargo) => cargo.type === "crew").map((cargo) => cargo.id),
    material_count: cargoHere.filter((cargo) => cargo.type === "material").length,
    active_repair: bridge.activeRepair
      ? {
          crew_id: bridge.activeRepair.crew_id,
          remaining_turns: bridge.activeRepair.remaining_turns,
          total_turns: bridge.activeRepair.total_turns,
        }
      : null,
  };
}

export function publicState(game, serverInfo) {
  return {
    game: "bridge-repair",
    level: game.cfg.level,
    status: game.status,
    end_reason: game.end_reason,
    turn: game.turn,
    horizon: game.cfg.horizon,
    score: computeScore(game),
    ledger: computeLedger(game),
    rules: {
      turn_order:
        "Travel advances, boat actions resolve in boat order, inspectors update, repairs update, bridge quality decays, then score is recorded.",
      inspection:
        "Inspectors reveal a bridge quality after staying at the bridge dock for the configured number of turns.",
      repair:
        "An idle crew and one material at a bridge dock automatically start a repair if the bridge is below excellent condition.",
      decay_every: game.cfg.decayEvery,
      inspect_turns: game.cfg.inspectTurns,
    },
    nodes: game.world.nodes,
    edges: game.world.edges,
    regions: regionHealth(game),
    bridges: game.bridges.map((bridge) => bridgeView(game, bridge)),
    boats: game.boats.map((boat) => ({
      id: boat.id,
      node_id: boat.node_id,
      capacity: boat.capacity,
      cargo: boat.cargo,
      destination: boat.destination,
      remaining_travel: boat.remaining_travel,
      completed_moves: boat.completed_moves,
    })),
    cargo: [...game.cargoById.values()].filter((cargo) => !cargo.consumed).map((cargo) => cargoView(cargo, game.turn)),
    recent_reports: game.recentReports.slice(-24),
    server_info: serverInfo ? serverInfo() : null,
  };
}
