export function deepClone(value) {
  return value == null ? value : JSON.parse(JSON.stringify(value));
}
