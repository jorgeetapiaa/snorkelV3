/**
 * LRU cache of open SSTableReader instances.
 * Capacity: 32 open readers.
 */

import { SSTableMeta } from './types';
import { SSTableReader } from './sstable_reader';
import { Stats } from './stats';

export class TableCache {
  constructor(private _stats: Stats) {}

  async get(_meta: SSTableMeta): Promise<SSTableReader> {
    void this._stats;
    throw new Error('not implemented');
  }

  async evict(_filename: string): Promise<void> {
    throw new Error('not implemented');
  }

  async clear(): Promise<void> {
    throw new Error('not implemented');
  }
}
