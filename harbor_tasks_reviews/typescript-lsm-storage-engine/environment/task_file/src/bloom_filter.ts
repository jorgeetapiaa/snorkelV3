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

  private hash1(_key: Buffer): number {
    void _key;
    throw new Error('not implemented');
  }

  private hash2(_key: Buffer): number {
    void _key;
    throw new Error('not implemented');
  }

  add(_key: Buffer): void {
    throw new Error('not implemented');
  }

  mightContain(_key: Buffer): boolean {
    void this.bits;
    void this.numHashFunctions;
    void this.numBits;
    throw new Error('not implemented');
  }

  serialize(): Buffer {
    throw new Error('not implemented');
  }

  static deserialize(_buf: Buffer): BloomFilter {
    throw new Error('not implemented');
  }
}
