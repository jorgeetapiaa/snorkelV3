export function hashString(text) {
  let hash = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function combineSeeds(seed, salt) {
  return (Number(seed) >>> 0) ^ (Number(salt) >>> 0) ^ 0x9e3779b9;
}

export class Random {
  constructor(seed) {
    let state = (Number(seed) >>> 0) || 0x12345678;
    state = (state + 0x9e3779b9) >>> 0;
    state = Math.imul(state ^ (state >>> 16), 0x85ebca6b) >>> 0;
    state = Math.imul(state ^ (state >>> 13), 0xc2b2ae35) >>> 0;
    state ^= state >>> 16;
    this.state = state >>> 0 || 0x12345678;
    for (let i = 0; i < 8; i += 1) this.next();
  }

  next() {
    let x = this.state;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    this.state = x >>> 0;
    return this.state / 0x100000000;
  }

  int(min, max) {
    return min + Math.floor(this.next() * (max - min + 1));
  }

  choice(values) {
    return values[this.int(0, values.length - 1)];
  }

  shuffle(values) {
    const arr = [...values];
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = this.int(0, i);
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }
}
