/**
 * Iterator over a deserialized SSTable data block.
 */

import { BlockEntry } from './block_builder';
import { compareInternalKeys } from './comparator';

function parseBlock(blockData: Buffer): BlockEntry[] {
  const entries: BlockEntry[] = [];
  // Strip last 4 bytes (crc32)
  const body = blockData.slice(0, blockData.length - 4);
  let offset = 0;
  if (body.length < 4) return entries;
  const numEntries = body.readUInt32BE(offset); offset += 4;

  for (let i = 0; i < numEntries; i++) {
    if (offset + 4 > body.length) break;
    const keyLen = body.readUInt32BE(offset); offset += 4;
    if (offset + keyLen > body.length) break;
    const internalKey = Buffer.from(body.slice(offset, offset + keyLen)); offset += keyLen;
    if (offset + 4 > body.length) break;
    const valLen = body.readUInt32BE(offset); offset += 4;
    let value: Buffer | null = null;
    if (valLen > 0) {
      if (offset + valLen > body.length) break;
      value = Buffer.from(body.slice(offset, offset + valLen));
      offset += valLen;
    }
    entries.push({ internalKey, value });
  }
  return entries;
}

export class BlockIterator {
  private entries: BlockEntry[];
  private pos: number;

  constructor(blockData: Buffer) {
    this.entries = parseBlock(blockData);
    this.pos = 0;
  }

  seek(target: Buffer): void {
    // Binary search for first entry >= target
    let lo = 0;
    let hi = this.entries.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (compareInternalKeys(this.entries[mid].internalKey, target) < 0) {
        lo = mid + 1;
      } else {
        hi = mid;
      }
    }
    this.pos = lo;
  }

  seekToFirst(): void {
    this.pos = 0;
  }

  next(): void {
    this.pos++;
  }

  valid(): boolean {
    return this.pos < this.entries.length;
  }

  key(): Buffer {
    if (!this.valid()) throw new Error('iterator not valid');
    return this.entries[this.pos].internalKey;
  }

  value(): Buffer | null {
    if (!this.valid()) throw new Error('iterator not valid');
    return this.entries[this.pos].value;
  }
}
