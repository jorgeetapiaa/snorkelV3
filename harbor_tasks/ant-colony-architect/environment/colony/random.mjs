function mixCoordinates(coordinates) {
  let hash = 2166136261 >>> 0;
  for (const coordinate of coordinates) {
    let value = Number(coordinate) >>> 0;
    for (let byte = 0; byte < 4; byte += 1) {
      hash ^= value & 0xff;
      hash = Math.imul(hash, 16777619) >>> 0;
      value >>>= 8;
    }
  }
  hash ^= hash >>> 13;
  hash = Math.imul(hash, 0x5bd1e995) >>> 0;
  hash ^= hash >>> 15;
  return hash >>> 0;
}

export function fixedRoll(...coordinates) {
  return mixCoordinates(coordinates) / 4294967296;
}

export function fixedIndex(bound, ...coordinates) {
  return Math.floor(fixedRoll(...coordinates) * bound) % bound;
}
