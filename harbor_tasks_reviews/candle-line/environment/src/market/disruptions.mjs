import { clamp, round } from "../util/math.mjs";
import { jitterProfile, profileLabel } from "../scents/profiles.mjs";

export function settleIncomingShipment(shipment, rng) {
  const reliabilityPenalty = 1 - shipment.reliability;
  const quantityLoss = rng.chance(0.18 + reliabilityPenalty * 0.55)
    ? rng.int(0, Math.max(0, Math.floor(shipment.quantity * (0.08 + reliabilityPenalty * 0.28))))
    : 0;
  const driftAmount = shipment.kind === "wax"
    ? 0.01 + reliabilityPenalty * 0.04
    : 0.02 + reliabilityPenalty * 0.08;
  const trueProfile = jitterProfile(shipment.trueProfile, rng, driftAmount);
  const observedProfile = profileLabel(jitterProfile(shipment.observedProfile, rng, driftAmount * 0.75));
  return {
    ...shipment,
    quantity: Math.max(0, shipment.quantity - quantityLoss),
    trueProfile,
    observedProfile,
    uncertainty: round(clamp(shipment.uncertainty + reliabilityPenalty * 0.04, 0.03, 0.26), 3),
    disruptionNote: quantityLoss > 0 ? "short_shipment" : "on_time",
  };
}
