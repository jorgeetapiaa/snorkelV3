import { makeId } from "../util/ids.mjs";
import { settleIncomingShipment } from "./disruptions.mjs";

export function advanceIncomingShipments(game, monthTotals) {
  const remaining = [];
  for (const shipment of game.incomingShipments) {
    shipment.arrivalWeeks -= 1;
    if (shipment.arrivalWeeks > 0) {
      remaining.push(shipment);
      continue;
    }
    const settled = settleIncomingShipment(shipment, game.rng);
    if (settled.quantity > 0) {
      game.inventory.push({
        inventoryLotId: makeId("inv", game.nextInventoryId++),
        sourceLotId: settled.sourceLotId,
        displayName: settled.displayName,
        kind: settled.kind,
        waxType: settled.waxType || null,
        family: settled.family,
        role: settled.role,
        supplier: settled.supplier,
        reliability: settled.reliability,
        quantity: settled.quantity,
        observedProfile: settled.observedProfile,
        trueProfile: settled.trueProfile,
        uncertainty: settled.uncertainty,
        storageRisk: settled.storageRisk,
        contaminationIndex: settled.contaminationIndex,
        costBasis: settled.costBasis,
        ageWeeks: 0,
      });
    } else {
      monthTotals.wasteCost += 25;
    }
    if (settled.disruptionNote !== "on_time") monthTotals.delayedShipments += 1;
  }
  game.incomingShipments = remaining;
}
