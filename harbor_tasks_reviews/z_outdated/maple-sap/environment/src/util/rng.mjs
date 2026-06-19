export class RNG {
  constructor(seed) {
    this.state = (Number(seed) >>> 0) || 0x6d2b79f5;
  }

  nextU32() {
    let t = (this.state += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0);
  }

  float() {
    return this.nextU32() / 0x100000000;
  }

  int(minInclusive, maxInclusive) {
    return minInclusive + Math.floor(this.float() * (maxInclusive - minInclusive + 1));
  }

  choice(values) {
    return values[this.int(0, values.length - 1)];
  }
}
