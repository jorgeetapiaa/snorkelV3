function hashString(value) {
  let hash = 2166136261 >>> 0;
  for (let i = 0; i < value.length; i += 1) {
    hash ^= value.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function mixSeed(seed, salt) {
  const base = Number(seed) >>> 0;
  return (base ^ hashString(String(salt)) ^ 0x9e3779b9) >>> 0;
}

export class RNG {
  constructor(seed) {
    this.state = (Number(seed) >>> 0) || 0x12345678;
  }

  next() {
    this.state = (this.state + 0x6d2b79f5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  int(min, max) {
    return Math.floor(this.range(min, max + 1));
  }

  range(min, max) {
    return min + (max - min) * this.next();
  }

  pick(items) {
    if (!Array.isArray(items) || items.length === 0) return null;
    return items[Math.floor(this.next() * items.length)];
  }
}
