/**
 * Compaction logic: merges SSTables from one level into the next.
 * Drops superseded versions and eligible tombstones.
 */

import { LevelManager } from './level_manager';
import { TableCache } from './table_cache';
import { Stats } from './stats';

export async function runCompaction(
  _levelManager: LevelManager,
  _tableCache: TableCache,
  _stats: Stats,
  _oldestSnapshotSeq: number
): Promise<number> {
  throw new Error('not implemented');
}
