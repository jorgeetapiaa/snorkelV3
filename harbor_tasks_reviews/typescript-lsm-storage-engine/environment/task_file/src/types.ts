export interface Entry {
  key: string;
  value: string;
  sequence: number;
}

export interface ScanOptions {
  start?: string;
  end?: string;
  limit?: number;
  reverse?: boolean;
  snapshotId?: number;
}

export interface SSTableMeta {
  id: number;
  filename: string;
  minKey: Buffer;
  maxKey: Buffer;
  fileSize: number;
  level: number;
}

export interface StatsSnapshot {
  memtable_entries: number;
  memtable_size_bytes: number;
  l0_files: number;
  l1_files: number;
  l2_files: number;
  bloom_queries: number;
  bloom_hits: number;
  total_writes: number;
  total_reads: number;
  compactions_run: number;
}
