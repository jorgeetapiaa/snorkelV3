/**
 * Probabilistic skip list for MemTable storage.
 * Keys are sorted by the internal key comparator.
 */

import { compareInternalKeys } from './comparator';

export interface SkipListEntry {
  internalKey: Buffer;
  value: Buffer | null;
}

export interface SkipListIterator {
  seek(target: Buffer): void;
  next(): void;
  valid(): boolean;
  key(): Buffer;
  value(): Buffer | null;
}

interface SkipNode {
  entry: SkipListEntry;
  forward: (SkipNode | null)[];
}

const MAX_LEVELS = 12;
const PROBABILITY = 0.25;

export class SkipList {
  private head: SkipNode;
  private level = 1;
  private _size = 0;

  constructor() {
    this.head = {
      entry: { internalKey: Buffer.alloc(0), value: null },
      forward: new Array(MAX_LEVELS).fill(null),
    };
  }

  private randomLevel(): number {
    let lvl = 1;
    while (Math.random() < PROBABILITY && lvl < MAX_LEVELS) lvl++;
    return lvl;
  }

  insert(_entry: SkipListEntry): void {
    void _entry;
    void compareInternalKeys;
    throw new Error('not implemented');
  }

  get(_internalKey: Buffer): SkipListEntry | undefined {
    void _internalKey;
    throw new Error('not implemented');
  }

  iterator(): SkipListIterator {
    throw new Error('not implemented');
  }

  size(): number {
    return this._size;
  }
}
