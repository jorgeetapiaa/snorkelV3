/**
 * MemTable: in-memory write buffer backed by a skip list.
 * Flushed to L0 SSTable when size exceeds threshold.
 */

import { SkipList, SkipListIterator } from './skiplist';

export const MEMTABLE_SIZE_THRESHOLD = 4 * 1024 * 1024;

export class MemTable {
  private skipList = new SkipList();
  private _sizeBytes = 0;

  put(_userKey: string, _value: string, _seq: number): void {
    void this.skipList;
    throw new Error('not implemented');
  }

  delete(_userKey: string, _seq: number): void {
    throw new Error('not implemented');
  }

  get(_userKey: string, _readSeq: number): { value: string; seq: number } | null {
    throw new Error('not implemented');
  }

  scan(
    _startKey: string | undefined,
    _endKey: string | undefined,
    _readSeq: number,
  ): Map<string, { value: string | null; seq: number }> {
    throw new Error('not implemented');
  }

  iterator(): SkipListIterator {
    throw new Error('not implemented');
  }

  size(): number {
    return this._sizeBytes;
  }

  estimatedEntries(): number {
    return this.skipList.size();
  }

  isFull(): boolean {
    return this._sizeBytes >= MEMTABLE_SIZE_THRESHOLD;
  }
}
