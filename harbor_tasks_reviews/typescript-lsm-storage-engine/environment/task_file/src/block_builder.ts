/**
 * Builds a single data block for an SSTable.
 * Up to BLOCK_MAX_ENTRIES entries per block.
 */

export const BLOCK_MAX_ENTRIES = 64;

export interface BlockEntry {
  internalKey: Buffer;
  value: Buffer | null;
}

export class BlockBuilder {
  private entries: BlockEntry[] = [];

  add(_internalKey: Buffer, _value: Buffer | null): void {
    throw new Error('not implemented');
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
    throw new Error('not implemented');
  }

  lastKey(): Buffer | null {
    if (this.entries.length === 0) return null;
    return this.entries[this.entries.length - 1].internalKey;
  }

  getEntries(): BlockEntry[] {
    return this.entries;
  }
}
