/**
 * Bloom filter for SSTable key membership tests.
 * Uses FNV-1a and MurmurHash-inspired dual hashing.
 */

export class BloomFilter {
  private bits: Uint8Array;
  private numHashFunctions: number;
  private numBits: number;

  constructor(expectedItems: number, falsePositiveRate: number) {
    this.numBits = Math.ceil(
      (-expectedItems * Math.log(falsePositiveRate)) / (Math.LN2 * Math.LN2)
    );
    this.numBits = Math.max(this.numBits, 64);
    this.bits = new Uint8Array(Math.ceil(this.numBits / 8));
    this.numHashFunctions = Math.max(
      1,
      Math.round((this.numBits / expectedItems) * Math.LN2)
    );
  }

  private hash1(key: Buffer): number {
    let h = 2166136261;
    for (let i = 0; i < key.length; i++) {
      h ^= key[i];
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h;
  }

  private hash2(key: Buffer): number {
    let h = 0x9747b28c;
    for (let i = 0; i < key.length - 3; i += 4) {
      let k = key.readUInt32LE(i);
      k = Math.imul(k, 0xcc9e2d51) >>> 0;
      k = ((k << 15) | (k >>> 17)) >>> 0;
      k = Math.imul(k, 0x1b873593) >>> 0;
      h ^= k;
      h = ((h << 13) | (h >>> 19)) >>> 0;
      h = (Math.imul(h, 5) + 0xe6546b64) >>> 0;
    }
    return h >>> 0;
  }

  add(key: Buffer): void {
    const h1 = this.hash1(key);
    const h2 = this.hash2(key);
    for (let i = 0; i < this.numHashFunctions; i++) {
      const bitPos = ((h1 + i * h2) >>> 0) % this.numBits;
      this.bits[bitPos >>> 3] |= 1 << (bitPos & 7);
    }
  }

  mightContain(key: Buffer): boolean {
    const h1 = this.hash1(key);
    const h2 = this.hash2(key);
    for (let i = 0; i < this.numHashFunctions; i++) {
      const bitPos = ((h1 + i * h2) >>> 0) % this.numBits;
      if (!(this.bits[bitPos >>> 3] & (1 << (bitPos & 7)))) return false;
    }
    return true;
  }

  serialize(): Buffer {
    const header = Buffer.allocUnsafe(12);
    header.writeUInt32BE(this.numBits, 0);
    header.writeUInt32BE(this.numHashFunctions, 4);
    header.writeUInt32BE(this.bits.length, 8);
    return Buffer.concat([header, Buffer.from(this.bits)]);
  }

  static deserialize(buf: Buffer): BloomFilter {
    const numBits = buf.readUInt32BE(0);
    const numHashFunctions = buf.readUInt32BE(4);
    const byteLen = buf.readUInt32BE(8);
    const bf = new BloomFilter(1, 0.01);
    bf.numBits = numBits;
    bf.numHashFunctions = numHashFunctions;
    bf.bits = new Uint8Array(buf.buffer, buf.byteOffset + 12, byteLen);
    return bf;
  }
}
