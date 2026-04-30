export const TILE_TYPES = Object.freeze({
  EMPTY: "empty",
  BUILDING_HIGH: "building_high",
  BUILDING_LOW: "building_low",
  POWERPLANT: "powerplant",
  MUD: "mud",
  SPIKE: "spike",
  BOULDER: "boulder",
  BED: "bed",
});

export const FLOOR_POWER = Object.freeze({
  [TILE_TYPES.BUILDING_HIGH]: 500,
  [TILE_TYPES.BUILDING_LOW]: 250,
});

export const BUILDING_FLOOR_COUNT = Object.freeze({
  [TILE_TYPES.BUILDING_HIGH]: 2,
  [TILE_TYPES.BUILDING_LOW]: 2,
  [TILE_TYPES.POWERPLANT]: 1,
});

export const COMMAND_COSTS = Object.freeze({
  turn_north: 10,
  turn_south: 10,
  turn_east: 10,
  turn_west: 10,
  stomp: 30,
  powerup: 30,
});

export const COMMAND_TYPES = Object.freeze(Object.keys(COMMAND_COSTS));

export const POWERPLANT_MULTIPLIER = 2;
export const POWERUP_BONUS_FRACTION = 0.5;
export const SPIKE_MULTIPLIER = 0.5;
export const HORIZON = 15;

export function isBuildingTile(type) {
  return (
    type === TILE_TYPES.BUILDING_HIGH ||
    type === TILE_TYPES.BUILDING_LOW ||
    type === TILE_TYPES.POWERPLANT
  );
}

export function isPassable(type) {
  return type !== TILE_TYPES.BOULDER;
}
