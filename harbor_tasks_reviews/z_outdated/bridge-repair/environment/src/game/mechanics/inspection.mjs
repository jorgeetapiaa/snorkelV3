import { addReport } from "./events.mjs";

export function updateInspections(game) {
  const bridgeByNode = new Map(game.bridges.map((bridge) => [bridge.node_id, bridge]));
  for (const inspector of game.inspectors) {
    if (inspector.location.kind !== "node") {
      inspector.site_turns = 0;
      inspector.assigned_bridge_id = null;
      continue;
    }
    const bridge = bridgeByNode.get(inspector.location.node_id);
    if (!bridge) {
      inspector.site_turns = 0;
      inspector.assigned_bridge_id = null;
      continue;
    }
    if (inspector.assigned_bridge_id !== bridge.id) {
      inspector.assigned_bridge_id = bridge.id;
      inspector.site_turns = 0;
    }
    inspector.site_turns += 1;
    if (inspector.site_turns >= game.cfg.inspectTurns) {
      const previousTurn = bridge.lastInspection?.turn;
      bridge.lastInspection = { turn: game.turn, quality: bridge.quality, inspector_id: inspector.id };
      if (previousTurn !== game.turn) {
        addReport(game, { event: "inspect", bridge_id: bridge.id, inspector_id: inspector.id, quality: bridge.quality });
      }
    }
  }
}
