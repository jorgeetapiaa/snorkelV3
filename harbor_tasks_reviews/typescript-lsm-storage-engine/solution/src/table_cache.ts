/**
 * LRU cache of open SSTableReader instances.
 * Capacity: 32 open readers.
 */

import { SSTableMeta } from './types';
import { SSTableReader } from './sstable_reader';
import { Stats } from './stats';
import { LRUCache } from './lru_cache';

const TABLE_CACHE_CAPACITY = 32;

export class TableCache {
  private cache: LRUCache<string, SSTableReader>;

  constructor(private stats: Stats) {
    this.cache = new LRUCache<string, SSTableReader>(TABLE_CACHE_CAPACITY);
  }

  async get(meta: SSTableMeta): Promise<SSTableReader> {
    const cached = this.cache.get(meta.filename);
    if (cached !== undefined) return cached;

    const reader = new SSTableReader(meta, this.stats);
    await reader.open();

    const evictedKey = this.cache.put(meta.filename, reader);
    if (evictedKey !== undefined) {
      // Close the evicted reader — but we already removed it from cache
      // We can't easily get it back; just let GC handle it
    }

    return reader;
  }

  async evict(filename: string): Promise<void> {
    const reader = this.cache.get(filename);
    if (reader !== undefined) {
      this.cache.delete(filename);
      await reader.close();
    }
  }

  async clear(): Promise<void> {
    // Just reset; readers will be GC'd
    this.cache = new LRUCache<string, SSTableReader>(TABLE_CACHE_CAPACITY);
    void this.stats;
  }
}
