import crypto from "node:crypto";

function seedToInt(seed) {
  const digest = crypto.createHash("sha256").update(String(seed)).digest();
  return digest.readUInt32LE(0) || 1;
}

export class RNG {
  constructor(seed) {
    this.state = seedToInt(seed);
  }

  nextU32() {
    let x = this.state >>> 0;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    this.state = x >>> 0;
    return this.state;
  }

  float() {
    return this.nextU32() / 0xffffffff;
  }

  int(min, max) {
    return min + (this.nextU32() % (max - min + 1));
  }

  choice(values) {
    return values[this.int(0, values.length - 1)];
  }
}
