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
  seekToFirst(): void;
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
      forward: new Array<SkipNode | null>(MAX_LEVELS).fill(null),
    };
  }

  private randomLevel(): number {
    let lvl = 1;
    while (Math.random() < PROBABILITY && lvl < MAX_LEVELS) lvl++;
    return lvl;
  }

  insert(entry: SkipListEntry): void {
    const update: (SkipNode | null)[] = new Array<SkipNode | null>(MAX_LEVELS).fill(null);
    let cur: SkipNode = this.head;

    for (let i = this.level - 1; i >= 0; i--) {
      while (
        cur.forward[i] !== null &&
        compareInternalKeys(cur.forward[i]!.entry.internalKey, entry.internalKey) < 0
      ) {
        cur = cur.forward[i]!;
      }
      update[i] = cur;
    }

    // Check if key already exists (same internal key = same user key + seq + type)
    const next = cur.forward[0];
    if (next !== null && compareInternalKeys(next.entry.internalKey, entry.internalKey) === 0) {
      next.entry.value = entry.value;
      return;
    }

    const newLevel = this.randomLevel();
    if (newLevel > this.level) {
      for (let i = this.level; i < newLevel; i++) {
        update[i] = this.head;
      }
      this.level = newLevel;
    }

    const newNode: SkipNode = {
      entry,
      forward: new Array<SkipNode | null>(newLevel).fill(null),
    };

    for (let i = 0; i < newLevel; i++) {
      newNode.forward[i] = update[i]!.forward[i];
      update[i]!.forward[i] = newNode;
    }
    this._size++;
  }

  get(internalKey: Buffer): SkipListEntry | undefined {
    let cur: SkipNode = this.head;
    for (let i = this.level - 1; i >= 0; i--) {
      while (
        cur.forward[i] !== null &&
        compareInternalKeys(cur.forward[i]!.entry.internalKey, internalKey) < 0
      ) {
        cur = cur.forward[i]!;
      }
    }
    const next = cur.forward[0];
    if (next !== null && compareInternalKeys(next.entry.internalKey, internalKey) === 0) {
      return next.entry;
    }
    return undefined;
  }

  iterator(): SkipListIterator {
    let cur: SkipNode | null = null;
    const head = this.head;
    const level = this.level;

    return {
      seekToFirst() {
        cur = head.forward[0];
      },
      seek(target: Buffer) {
        let node: SkipNode = head;
        for (let i = level - 1; i >= 0; i--) {
          while (
            node.forward[i] !== null &&
            compareInternalKeys(node.forward[i]!.entry.internalKey, target) < 0
          ) {
            node = node.forward[i]!;
          }
        }
        cur = node.forward[0];
      },
      next() {
        if (cur !== null) cur = cur.forward[0];
      },
      valid() {
        return cur !== null;
      },
      key() {
        if (cur === null) throw new Error('iterator not valid');
        return cur.entry.internalKey;
      },
      value() {
        if (cur === null) throw new Error('iterator not valid');
        return cur.entry.value;
      },
    };
  }

  size(): number {
    return this._size;
  }
}
