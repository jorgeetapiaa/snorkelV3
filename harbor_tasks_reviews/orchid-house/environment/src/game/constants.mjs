export const ACTION_TYPES = new Set([
  "BUY",
  "PLACE",
  "MOVE",
  "SET_CARE",
  "SET_PRICE",
  "SELL",
  "WAIT",
]);

export const INITIAL_ZONE_CARE = { water: 3, fertilizer: 3, light: 3 };
export const MAX_RECENT_SALES = 12;
export const MAX_LAST_TURN_EVENTS = 16;
