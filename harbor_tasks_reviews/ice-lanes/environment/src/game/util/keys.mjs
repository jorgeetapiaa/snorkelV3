export function key(x, y) {
  return `${x},${y}`;
}

export function parseKey(value) {
  const [x, y] = String(value).split(",").map(Number);
  return { x, y };
}
