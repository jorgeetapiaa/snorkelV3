import { INITIAL_ZONE_CARE } from "./constants.mjs";
import { clamp } from "../util/math.mjs";

export function createZones(levelSpec) {
  return levelSpec.zoneTemplates.map((zone) => ({
    ...zone,
    care: { ...INITIAL_ZONE_CARE },
    occupants: [],
  }));
}

export function zoneUsage(zone, plantsById) {
  return zone.occupants.reduce((acc, plantId) => acc + (plantsById.get(plantId)?.size || 0), 0);
}

export function zoneOpenCapacity(zone, plantsById) {
  return zone.capacity - zoneUsage(zone, plantsById);
}

export function effectiveZoneCare(zone) {
  return {
    water: clamp(zone.care.water + zone.climate_bias.water, 1, 5),
    fertilizer: clamp(zone.care.fertilizer + zone.climate_bias.fertilizer, 1, 5),
    light: clamp(zone.care.light + zone.climate_bias.light, 1, 5),
  };
}
