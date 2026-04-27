/**
 * Iterator over a deserialized SSTable data block.
 */

import { BlockEntry } from './block_builder';

export class BlockIterator {
  private entries: BlockEntry[];
  private pos: number;

  constructor(_blockData: Buffer) {
    this.entries = [];
    this.pos = 0;
    void _blockData;
  }

  seek(_target: Buffer): void {
    throw new Error('not implemented');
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
