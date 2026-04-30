export const CAT_REGISTRY = [
  { id: "catzilla", color: "green", priority: 0 },
  { id: "meowza", color: "red", priority: 1 },
  { id: "kingclaw", color: "blue", priority: 2 },
];

export const CAT_BY_ID = new Map(CAT_REGISTRY.map((entry) => [entry.id, entry]));

export const DIRECTIONS = ["north", "south", "east", "west"];

export const DIRECTION_VECTORS = {
  north: [0, -1],
  south: [0, 1],
  east: [1, 0],
  west: [-1, 0],
};

export const DIRECTION_OPPOSITE = {
  north: "south",
  south: "north",
  east: "west",
  west: "east",
};
