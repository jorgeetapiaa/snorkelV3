/**
 * DB: main orchestrator for the LSM storage engine.
 * Coordinates MemTable, WAL, SSTables, compaction, and snapshots.
 */

import * as fs from 'fs';
import { Entry, ScanOptions, StatsSnapshot } from './types';
import { MemTable } from './memtable';
import { WAL } from './wal';
import { WAL_TYPE_PUT, WAL_TYPE_DELETE } from './wal_entry';
import { LevelManager } from './level_manager';
import { SnapshotManager } from './snapshot_manager';
import { TableCache } from './table_cache';
import { SequenceNumberGenerator } from './sequence_number';
import { Stats } from './stats';
import { SSTableWriter } from './sstable_writer';
import { SSTableReader } from './sstable_reader';
import { runCompaction } from './compaction';
import { encodeInternalKey, decodeInternalKey, extractUserKey } from './key_encoder';
import { decodeValue } from './value_encoder';
import { compareInternalKeys } from './comparator';

export class DB {
  private memtable: MemTable = new MemTable();
  private wal: WAL = new WAL();
  private levelManager: LevelManager = new LevelManager();
  private snapshotManager: SnapshotManager = new SnapshotManager();
  private stats: Stats = new Stats();
  private tableCache: TableCache = new TableCache(this.stats);
  private seqGen: SequenceNumberGenerator = new SequenceNumberGenerator();
  private compacting = false;
  private flushing = false;

  async open(): Promise<void> {
    // Create data directories
    for (const dir of ['/tmp/lsmdb', '/tmp/lsmdb/L0', '/tmp/lsmdb/L1', '/tmp/lsmdb/L2', '/tmp/lsmdb/L3']) {
      await fs.promises.mkdir(dir, { recursive: true });
    }

    await this.levelManager.load();
    await this.wal.open();

    // Replay WAL
    const walEntries = await this.wal.replay();
    let maxSeq = 0;
    for (const entry of walEntries) {
      if (entry.seq > maxSeq) maxSeq = entry.seq;
      if (entry.type === WAL_TYPE_PUT) {
        this.memtable.put(entry.key, entry.value, entry.seq);
      } else {
        this.memtable.delete(entry.key, entry.seq);
      }
    }
    this.seqGen.advanceTo(maxSeq);

    // Sync stats with level manager
    const counts = this.levelManager.getFileCounts();
    this.stats.l0_files = counts.l0;
    this.stats.l1_files = counts.l1;
    this.stats.l2_files = counts.l2;
    this.stats.memtable_entries = this.memtable.estimatedEntries();
    this.stats.memtable_size_bytes = this.memtable.size();
  }

  async put(key: string, value: string): Promise<number> {
    const seq = this.seqGen.next();
    await this.wal.append({ type: WAL_TYPE_PUT, key, value, seq });
    this.memtable.put(key, value, seq);
    this.stats.total_writes++;
    this.stats.memtable_entries = this.memtable.estimatedEntries();
    this.stats.memtable_size_bytes = this.memtable.size();

    if (this.memtable.isFull()) {
      await this.maybeFlushMemtable();
    }

    return seq;
  }

  async delete(key: string): Promise<number | null> {
    // Check if key exists
    const current = await this.get(key, this.seqGen.peek());
    if (current === null) return null;

    const seq = this.seqGen.next();
    await this.wal.append({ type: WAL_TYPE_DELETE, key, value: '', seq });
    this.memtable.delete(key, seq);
    this.stats.total_writes++;
    this.stats.memtable_entries = this.memtable.estimatedEntries();
    this.stats.memtable_size_bytes = this.memtable.size();

    return seq;
  }

  async get(
    key: string,
    snapshotSeq?: number
  ): Promise<{ value: string; seq: number } | null> {
    this.stats.total_reads++;
    const readSeq = snapshotSeq !== undefined ? snapshotSeq : this.seqGen.peek();

    // Check memtable first
    const memResult = this.memtable.get(key, readSeq);
    if (memResult !== null) return memResult;

    // Check if memtable has a tombstone for this key at or before readSeq
    // We need to check if the memtable has ANY record of this key (including tombstones)
    // Actually memtable.get returns null for tombstones too, so we need another check
    const memTombstone = this.checkMemtableTombstone(key, readSeq);
    if (memTombstone) return null;

    // Check L0 files (newest first)
    const l0Files = this.levelManager.getL0Files();
    for (const meta of l0Files) {
      const reader = await this.tableCache.get(meta);
      const result = await reader.get(key, readSeq);
      if (result !== null) return result;
    }

    // Check L1, L2, L3
    for (let level = 1; level <= 3; level++) {
      const levelFiles = this.levelManager.getLevelFiles(level);
      // Binary search for candidate files by key range
      const candidates = levelFiles.filter((m) => {
        const ukBuf = Buffer.from(key, 'utf8');
        const minUserKey = extractUserKey(m.minKey);
        const maxUserKey = extractUserKey(m.maxKey);
        return ukBuf.compare(minUserKey) >= 0 && ukBuf.compare(maxUserKey) <= 0;
      });

      for (const meta of candidates) {
        const reader = await this.tableCache.get(meta);
        const result = await reader.get(key, readSeq);
        if (result !== null) return result;
      }
    }

    return null;
  }

  private checkMemtableTombstone(key: string, readSeq: number): boolean {
    // Use the skip list iterator to check for tombstones
    const seekKey = encodeInternalKey(key, readSeq, 0);
    const iter = this.memtable.iterator();
    iter.seek(seekKey);

    if (!iter.valid()) return false;
    const ikBuf = iter.key();
    const decoded = decodeInternalKey(ikBuf);
    if (decoded.userKey !== key) return false;
    if (decoded.seq > readSeq) return false;
    if (decoded.type === 1) return true; // tombstone
    return false;
  }

  async scan(opts: ScanOptions): Promise<Entry[]> {
    const readSeq = opts.snapshotId !== undefined ? opts.snapshotId : this.seqGen.peek();
    const limit = Math.min(opts.limit !== undefined ? opts.limit : 100, 1000);
    const reverse = opts.reverse || false;

    // Collect all visible entries across memtable and SSTables
    const merged = new Map<string, { value: string | null; seq: number }>();

    // Scan memtable
    const memEntries = this.memtable.scan(opts.start, opts.end, readSeq);
    for (const [k, v] of memEntries) {
      merged.set(k, v);
    }

    // Scan SSTables: L0 (all, newest first for overwrite), then L1-L3
    const l0Files = this.levelManager.getL0Files(); // newest first
    for (const meta of l0Files) {
      const reader = await this.tableCache.get(meta);
      await this.scanSSTable(reader, opts.start, opts.end, readSeq, merged);
    }

    for (let level = 1; level <= 3; level++) {
      const levelFiles = this.levelManager.getLevelFiles(level);
      for (const meta of levelFiles) {
        const reader = await this.tableCache.get(meta);
        await this.scanSSTable(reader, opts.start, opts.end, readSeq, merged);
      }
    }

    // Filter out tombstones and apply range bounds
    let entries: Entry[] = [];
    for (const [key, val] of merged) {
      if (val.value === null) continue; // tombstone
      if (opts.start !== undefined && key < opts.start) continue;
      if (opts.end !== undefined && key >= opts.end) continue;
      entries.push({ key, value: val.value, sequence: val.seq });
    }

    // Sort
    entries.sort((a, b) => a.key < b.key ? -1 : a.key > b.key ? 1 : 0);

    if (reverse) entries.reverse();

    if (limit >= 0) entries = entries.slice(0, limit);

    return entries;
  }

  private async scanSSTable(
    reader: SSTableReader,
    start: string | undefined,
    end: string | undefined,
    readSeq: number,
    merged: Map<string, { value: string | null; seq: number }>
  ): Promise<void> {
    const iter = reader.iterator();
    if (start !== undefined) {
      const seekBuf = encodeInternalKey(start, readSeq, 0);
      iter.seek(seekBuf);
    } else {
      iter.seekToFirst();
    }

    let lastUserKey: string | null = null;

    while (iter.valid()) {
      const ik = iter.key();
      const val = iter.value();
      const decoded = decodeInternalKey(ik);

      if (decoded.seq > readSeq) {
        iter.next();
        continue;
      }

      if (end !== undefined && decoded.userKey >= end) break;
      if (start !== undefined && decoded.userKey < start) {
        iter.next();
        continue;
      }

      // Skip if already have a newer version
      if (decoded.userKey === lastUserKey) {
        iter.next();
        continue;
      }

      lastUserKey = decoded.userKey;

      // Only add if not already in merged (memtable / newer SSTable wins)
      if (!merged.has(decoded.userKey)) {
        if (decoded.type === 1) {
          merged.set(decoded.userKey, { value: null, seq: decoded.seq });
        } else {
          const value = val !== null ? decodeValue(val) : null;
          merged.set(decoded.userKey, { value, seq: decoded.seq });
        }
      }

      iter.next();
    }
  }

  async createSnapshot(): Promise<{ id: number; sequence: number }> {
    const seq = this.seqGen.peek();
    const snap = this.snapshotManager.create(seq);
    return { id: snap.id, sequence: snap.sequence };
  }

  async releaseSnapshot(id: number): Promise<boolean> {
    return this.snapshotManager.release(id);
  }

  async getSnapshot(id: number): Promise<{ id: number; sequence: number } | null> {
    const snap = this.snapshotManager.get(id);
    if (!snap) return null;
    return { id: snap.id, sequence: snap.sequence };
  }

  async compact(): Promise<number> {
    if (this.compacting) return 0;
    this.compacting = true;
    try {
      const oldestSeq = this.snapshotManager.oldestSequence();
      const compacted = await runCompaction(
        this.levelManager,
        this.tableCache,
        this.stats,
        isFinite(oldestSeq) ? oldestSeq : 0
      );
      const counts = this.levelManager.getFileCounts();
      this.stats.l0_files = counts.l0;
      this.stats.l1_files = counts.l1;
      this.stats.l2_files = counts.l2;
      return compacted;
    } finally {
      this.compacting = false;
    }
  }

  async flush(): Promise<void> {
    if (this.flushing) return;
    this.flushing = true;
    try {
      await this.writeMemtableToSSTable();
    } finally {
      this.flushing = false;
    }
  }

  async reset(): Promise<void> {
    await this.levelManager.reset();
    await this.wal.truncate();
    await this.tableCache.clear();
    this.memtable = new MemTable();
    this.seqGen.reset();
    this.snapshotManager.reset();
    this.stats.reset();
  }

  getStats(): StatsSnapshot {
    this.stats.memtable_entries = this.memtable.estimatedEntries();
    this.stats.memtable_size_bytes = this.memtable.size();
    const counts = this.levelManager.getFileCounts();
    this.stats.l0_files = counts.l0;
    this.stats.l1_files = counts.l1;
    this.stats.l2_files = counts.l2;
    return this.stats.snapshot();
  }

  private async maybeFlushMemtable(): Promise<void> {
    if (!this.memtable.isFull()) return;
    await this.writeMemtableToSSTable();
  }

  private async writeMemtableToSSTable(): Promise<void> {
    if (this.memtable.estimatedEntries() === 0) return;

    const id = this.levelManager.getNextId();
    const filename = `/tmp/lsmdb/L0/sst_${id}.sst`;

    // Collect all entries from memtable iterator (already sorted)
    const iter = this.memtable.iterator();
    iter.seekToFirst();
    const entries: { internalKey: Buffer; value: Buffer | null }[] = [];
    while (iter.valid()) {
      entries.push({
        internalKey: Buffer.from(iter.key()),
        value: iter.value() !== null ? Buffer.from(iter.value()!) : null,
      });
      iter.next();
    }

    if (entries.length === 0) return;

    const writer = new SSTableWriter(filename, id, 0);
    const meta = await writer.write(entries);

    await this.levelManager.addL0File(meta);
    await this.wal.truncate();

    this.memtable = new MemTable();
    this.stats.memtable_entries = 0;
    this.stats.memtable_size_bytes = 0;

    const counts = this.levelManager.getFileCounts();
    this.stats.l0_files = counts.l0;
    this.stats.l1_files = counts.l1;
    this.stats.l2_files = counts.l2;
  }

  // Utility for sorting
  private compareUserKeyStrings(a: string, b: string): number {
    const aBuf = Buffer.from(a, 'utf8');
    const bBuf = Buffer.from(b, 'utf8');
    return aBuf.compare(bBuf);
  }

}
