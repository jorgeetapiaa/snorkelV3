/**
 * DB: main orchestrator for the LSM storage engine.
 * Coordinates MemTable, WAL, SSTables, compaction, and snapshots.
 */

import { Entry, ScanOptions, StatsSnapshot } from './types';
import { Stats } from './stats';

export class DB {
  private stats = new Stats();

  async open(): Promise<void> {
    // stub: no-op
  }

  async put(_key: string, _value: string): Promise<number> {
    return 0;
  }

  async delete(_key: string): Promise<number | null> {
    return null;
  }

  async get(
    _key: string,
    _snapshotSeq?: number
  ): Promise<{ value: string; seq: number } | null> {
    return null;
  }

  async scan(_opts: ScanOptions): Promise<Entry[]> {
    return [];
  }

  async createSnapshot(): Promise<{ id: number; sequence: number }> {
    return { id: 0, sequence: 0 };
  }

  async releaseSnapshot(_id: number): Promise<boolean> {
    return false;
  }

  async getSnapshot(_id: number): Promise<{ id: number; sequence: number } | null> {
    return null;
  }

  async compact(): Promise<number> {
    return 0;
  }

  async flush(): Promise<void> {
    // stub
  }

  async reset(): Promise<void> {
    this.stats.reset();
  }

  getStats(): StatsSnapshot {
    return this.stats.snapshot();
  }
}
