import { clamp } from "../../util/math.mjs";
import { addReport } from "./events.mjs";

function idleCrewAtBridge(game, bridge) {
  return game.crews.find(
    (crew) =>
      !crew.working_bridge_id &&
      crew.location.kind === "node" &&
      crew.location.node_id === bridge.node_id,
  );
}

function materialAtBridge(game, bridge) {
  return game.materials.find(
    (material) =>
      !material.consumed &&
      material.location.kind === "node" &&
      material.location.node_id === bridge.node_id,
  );
}

export function updateRepairs(game) {
  for (const bridge of game.bridges) {
    if (bridge.activeRepair) {
      bridge.activeRepair.remaining_turns -= 1;
      if (bridge.activeRepair.remaining_turns <= 0) {
        const crew = game.cargoById.get(bridge.activeRepair.crew_id);
        bridge.quality = clamp(bridge.quality + bridge.activeRepair.gain, 0, 100);
        bridge.completedRepairs += 1;
        if (crew) {
          crew.working_bridge_id = null;
          crew.repairs_completed += 1;
        }
        addReport(game, {
          event: "repair_complete",
          bridge_id: bridge.id,
          crew_id: bridge.activeRepair.crew_id,
          quality: bridge.quality,
        });
        bridge.activeRepair = null;
      }
      continue;
    }

    const crew = idleCrewAtBridge(game, bridge);
    const material = materialAtBridge(game, bridge);
    if (!crew || !material || bridge.quality >= 96) continue;
    material.consumed = true;
    material.location = { kind: "consumed" };
    const remaining = game.rng.int(game.cfg.repairTurns[0], game.cfg.repairTurns[1]);
    const gain = game.rng.int(game.cfg.repairGain[0], game.cfg.repairGain[1]);
    bridge.activeRepair = {
      crew_id: crew.id,
      material_id: material.id,
      remaining_turns: remaining,
      total_turns: remaining,
      gain,
    };
    crew.working_bridge_id = bridge.id;
    addReport(game, {
      event: "repair_start",
      bridge_id: bridge.id,
      crew_id: crew.id,
      material_id: material.id,
      expected_turns: remaining,
    });
  }
}
