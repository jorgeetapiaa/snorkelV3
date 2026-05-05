export const FLEET_REGISTRY = {
  carrier: { length: 5 },
  battleship: { length: 4 },
  cruiser_a: { length: 3 },
  cruiser_b: { length: 3 },
  destroyer_a: { length: 2 },
  destroyer_b: { length: 2 },
  patrol_a: { length: 2 },
  submarine: { length: 4 },
  frigate: { length: 3 },
};

export const ORIENTATIONS = ["horizontal", "vertical"];

export function fleetForLevel(level) {
  if (level === 1) {
    return [
      { ship_id: "battleship", length: 4 },
      { ship_id: "cruiser_a", length: 3 },
      { ship_id: "cruiser_b", length: 3 },
      { ship_id: "destroyer_a", length: 2 },
    ];
  }
  if (level === 2) {
    return [
      { ship_id: "carrier", length: 5 },
      { ship_id: "battleship", length: 4 },
      { ship_id: "cruiser_a", length: 3 },
      { ship_id: "cruiser_b", length: 3 },
      { ship_id: "destroyer_a", length: 2 },
    ];
  }
  return [
    { ship_id: "carrier", length: 5 },
    { ship_id: "battleship", length: 4 },
    { ship_id: "submarine", length: 4 },
    { ship_id: "cruiser_a", length: 3 },
    { ship_id: "cruiser_b", length: 3 },
    { ship_id: "destroyer_a", length: 2 },
    { ship_id: "destroyer_b", length: 2 },
  ];
}

export function shipCells(placement) {
  const { row, col, length, orientation } = placement;
  const cells = [];
  for (let i = 0; i < length; i += 1) {
    if (orientation === "horizontal") cells.push([row, col + i]);
    else cells.push([row + i, col]);
  }
  return cells;
}
