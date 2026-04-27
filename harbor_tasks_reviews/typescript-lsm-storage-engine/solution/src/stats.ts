/**
 * Storage engine statistics counters.
 */

import { StatsSnapshot } from './types';

export class Stats {
  memtable_entries = 0;
  memtable_size_bytes = 0;
  l0_files = 0;
  l1_files = 0;
  l2_files = 0;
  bloom_queries = 0;
  bloom_hits = 0;
  total_writes = 0;
  total_reads = 0;
  compactions_run = 0;

  snapshot(): StatsSnapshot {
    return {
      memtable_entries: this.memtable_entries,
      memtable_size_bytes: this.memtable_size_bytes,
      l0_files: this.l0_files,
      l1_files: this.l1_files,
      l2_files: this.l2_files,
      bloom_queries: this.bloom_queries,
      bloom_hits: this.bloom_hits,
      total_writes: this.total_writes,
      total_reads: this.total_reads,
      compactions_run: this.compactions_run,
    };
  }

  reset(): void {
    this.memtable_entries = 0;
    this.memtable_size_bytes = 0;
    this.l0_files = 0;
    this.l1_files = 0;
    this.l2_files = 0;
    this.bloom_queries = 0;
    this.bloom_hits = 0;
    this.total_writes = 0;
    this.total_reads = 0;
    this.compactions_run = 0;
  }
}
