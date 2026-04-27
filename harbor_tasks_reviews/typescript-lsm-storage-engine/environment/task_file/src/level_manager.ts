/**
 * Manages SSTable files across levels L0-L3.
 * State persisted to /tmp/lsmdb/MANIFEST as JSON.
 */

import { SSTableMeta } from './types';

export const L1_SIZE_LIMIT = 10 * 1024 * 1024;
export const L2_SIZE_LIMIT = 100 * 1024 * 1024;
export const L3_SIZE_LIMIT = 1000 * 1024 * 1024;
export const L0_MAX_FILES = 4;
export const MANIFEST_PATH = '/tmp/lsmdb/MANIFEST';

export interface CompactionInputs {
  level: number;
  inputs: SSTableMeta[];
}

export class LevelManager {
  private levels: SSTableMeta[][] = [[], [], [], []];
  private nextId = 1;

  async load(): Promise<void> {
    throw new Error('not implemented');
  }

  async save(): Promise<void> {
    throw new Error('not implemented');
  }

  async addL0File(_meta: SSTableMeta): Promise<void> {
    throw new Error('not implemented');
  }

  needsCompaction(): boolean {
    void this.levels;
    throw new Error('not implemented');
  }

  pickCompactionInputs(): CompactionInputs | null {
    throw new Error('not implemented');
  }

  async applyCompaction(
    _level: number,
    _inputs: SSTableMeta[],
    _newFiles: SSTableMeta[]
  ): Promise<void> {
    throw new Error('not implemented');
  }

  getOverlappingFiles(_level: number, _minKey: Buffer, _maxKey: Buffer): SSTableMeta[] {
    throw new Error('not implemented');
  }

  getL0Files(): SSTableMeta[] {
    return this.levels[0];
  }

  getLevelFiles(_level: number): SSTableMeta[] {
    return this.levels[_level] || [];
  }

  getNextId(): number {
    return this.nextId++;
  }

  getFileCounts(): { l0: number; l1: number; l2: number; l3: number } {
    return {
      l0: this.levels[0].length,
      l1: this.levels[1].length,
      l2: this.levels[2].length,
      l3: this.levels[3].length,
    };
  }

  async reset(): Promise<void> {
    throw new Error('not implemented');
  }
}
