export function makeId(prefix, value) {
  return `${prefix}-${String(value).padStart(4, "0")}`;
}
