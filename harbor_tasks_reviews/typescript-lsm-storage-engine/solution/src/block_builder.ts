/**
 * Builds a single data block for an SSTable.
 * Up to BLOCK_MAX_ENTRIES entries per block.
 */

import * as crypto from 'crypto';

function crc32buf(buf: Buffer): number {
  // Use Node's built-in checksum via a simple CRC32 implementation
  let crc = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    crc ^= buf[i];
    for (let j = 0; j < 8; j++) {
      crc = (crc >>> 1) ^ (-(crc & 1) & 0xedb88320);
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}
void crypto; // suppress unused import

export const BLOCK_MAX_ENTRIES = 64;

export interface BlockEntry {
  internalKey: Buffer;
  value: Buffer | null;
}

export class BlockBuilder {
  private entries: BlockEntry[] = [];

  add(internalKey: Buffer, value: Buffer | null): void {
    this.entries.push({ internalKey, value });
  }

  isFull(): boolean {
    return this.entries.length >= BLOCK_MAX_ENTRIES;
  }

  isEmpty(): boolean {
    return this.entries.length === 0;
  }

  count(): number {
    return this.entries.length;
  }

  finish(): Buffer {
    // [num_entries: 4 bytes]
    // For each entry: [key_len: 4][key_bytes][val_len: 4][val_bytes]
    // [crc32: 4 bytes]
    const parts: Buffer[] = [];
    const numBuf = Buffer.allocUnsafe(4);
    numBuf.writeUInt32BE(this.entries.length, 0);
    parts.push(numBuf);

    for (const entry of this.entries) {
      const keyLenBuf = Buffer.allocUnsafe(4);
      keyLenBuf.writeUInt32BE(entry.internalKey.length, 0);
      parts.push(keyLenBuf);
      parts.push(entry.internalKey);

      const valLen = entry.value ? entry.value.length : 0;
      const valLenBuf = Buffer.allocUnsafe(4);
      valLenBuf.writeUInt32BE(valLen, 0);
      parts.push(valLenBuf);
      if (entry.value) parts.push(entry.value);
    }

    const body = Buffer.concat(parts);
    const checksum = crc32buf(body);
    const crcBuf = Buffer.allocUnsafe(4);
    crcBuf.writeUInt32BE(checksum, 0);
    return Buffer.concat([body, crcBuf]);
  }

  lastKey(): Buffer | null {
    if (this.entries.length === 0) return null;
    return this.entries[this.entries.length - 1].internalKey;
  }

  getEntries(): BlockEntry[] {
    return this.entries;
  }
}
