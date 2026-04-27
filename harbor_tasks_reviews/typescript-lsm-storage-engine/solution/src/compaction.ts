/**
 * Compaction logic: merges SSTables from one level into the next.
 * Drops superseded versions and eligible tombstones.
 */

import { LevelManager } from './level_manager';
import { TableCache } from './table_cache';
import { Stats } from './stats';
import { SSTableMeta } from './types';
import { SSTableWriter } from './sstable_writer';
import { SSTableReader } from './sstable_reader';
import { MergeIterator } from './merge_iterator';
import { decodeInternalKey } from './key_encoder';

const MAX_SST_SIZE = 2 * 1024 * 1024; // 2MB per output SSTable

export async function runCompaction(
  levelManager: LevelManager,
  tableCache: TableCache,
  stats: Stats,
  oldestSnapshotSeq: number
): Promise<number> {
  if (!levelManager.needsCompaction()) return 0;

  const compactionInputs = levelManager.pickCompactionInputs();
  if (compactionInputs === null) return 0;

  const { level, inputs } = compactionInputs;
  if (inputs.length === 0) return 0;

  // Open all input iterators
  type SSTIter = ReturnType<SSTableReader['iterator']>;
  const iterEntries: { iter: SSTIter; priority: number }[] = [];

  for (let i = 0; i < inputs.length; i++) {
    const meta = inputs[i];
    const reader = await tableCache.get(meta);
    const iter = reader.iterator();
    // For L0 files, priority by id (higher id = more recent = lower priority number = comes first)
    // For L1+ files, priority is insertion order
    const priority = level === 0 && meta.level === 0 ? -meta.id : i + 1000;
    iterEntries.push({ iter, priority });
  }

  const mergeIter = new MergeIterator(iterEntries);
  mergeIter.seekToFirst();

  // Collect all entries, deduplicating and filtering tombstones
  const outputEntries: { internalKey: Buffer; value: Buffer | null }[] = [];

  let lastUserKey: string | null = null;
  let seenCurrentKey = false;

  while (mergeIter.valid()) {
    const ik = mergeIter.key();
    const val = mergeIter.value();
    const decoded = decodeInternalKey(ik);

    const isNewKey = decoded.userKey !== lastUserKey;

    if (isNewKey) {
      lastUserKey = decoded.userKey;
      seenCurrentKey = false;
    }

    if (!seenCurrentKey) {
      // This is the newest version of this key
      seenCurrentKey = true;

      if (decoded.type === 1) {
        // Tombstone: keep if any snapshot could see it (seq >= oldestSnapshotSeq)
        // or if there might be older versions in lower levels
        if (decoded.seq >= oldestSnapshotSeq || oldestSnapshotSeq === 0) {
          outputEntries.push({ internalKey: Buffer.from(ik), value: null });
        }
        // If oldestSnapshotSeq > decoded.seq, no snapshot needs this tombstone; drop it
      } else {
        outputEntries.push({ internalKey: Buffer.from(ik), value: val ? Buffer.from(val) : null });
      }
    } else {
      // Older version of same key
      // Keep if some snapshot could see this specific version
      if (decoded.seq >= oldestSnapshotSeq) {
        outputEntries.push({ internalKey: Buffer.from(ik), value: val ? Buffer.from(val) : null });
      }
      // Else drop: no snapshot needs this old version
    }

    mergeIter.next();
  }

  if (outputEntries.length === 0) {
    await levelManager.applyCompaction(level, inputs, []);
    stats.compactions_run++;
    return inputs.length;
  }

  // Write output SSTables
  const targetLevel = level === 0 ? 1 : Math.min(level + 1, 3);
  const newFiles: SSTableMeta[] = [];
  let estimatedSize = 0;
  const batchEntries: typeof outputEntries = [];

  const flushBatch = async () => {
    if (batchEntries.length === 0) return;
    const id = levelManager.getNextId();
    const filename = `/tmp/lsmdb/L${targetLevel}/sst_${id}.sst`;
    const writer = new SSTableWriter(filename, id, targetLevel);
    const meta = await writer.write([...batchEntries]);
    newFiles.push(meta);
    batchEntries.length = 0;
    estimatedSize = 0;
  };

  for (const entry of outputEntries) {
    batchEntries.push(entry);
    estimatedSize += entry.internalKey.length + (entry.value ? entry.value.length : 0);
    if (estimatedSize >= MAX_SST_SIZE) {
      await flushBatch();
    }
  }
  await flushBatch();

  await levelManager.applyCompaction(level, inputs, newFiles);
  stats.compactions_run++;

  // Evict compacted readers from cache
  for (const m of inputs) {
    await tableCache.evict(m.filename);
  }

  const counts = levelManager.getFileCounts();
  stats.l0_files = counts.l0;
  stats.l1_files = counts.l1;
  stats.l2_files = counts.l2;

  return inputs.length;
}
