/**
 * Manages SSTable files across levels L0-L3.
 * State persisted to /tmp/lsmdb/MANIFEST as JSON.
 */

import * as fs from 'fs';
import * as path from 'path';
import { SSTableMeta } from './types';
import { compareInternalKeys } from './comparator';

export const L1_SIZE_LIMIT = 10 * 1024 * 1024;
export const L2_SIZE_LIMIT = 100 * 1024 * 1024;
export const L3_SIZE_LIMIT = 1000 * 1024 * 1024;
export const L0_MAX_FILES = 4;
export const MANIFEST_PATH = '/tmp/lsmdb/MANIFEST';

export interface CompactionInputs {
  level: number;
  inputs: SSTableMeta[];
}

interface ManifestEntry {
  id: number;
  filename: string;
  minKey: string; // base64
  maxKey: string; // base64
  fileSize: number;
  level: number;
}

function metaToEntry(meta: SSTableMeta): ManifestEntry {
  return {
    id: meta.id,
    filename: meta.filename,
    minKey: meta.minKey.toString('base64'),
    maxKey: meta.maxKey.toString('base64'),
    fileSize: meta.fileSize,
    level: meta.level,
  };
}

function entryToMeta(e: ManifestEntry): SSTableMeta {
  return {
    id: e.id,
    filename: e.filename,
    minKey: Buffer.from(e.minKey, 'base64'),
    maxKey: Buffer.from(e.maxKey, 'base64'),
    fileSize: e.fileSize,
    level: e.level,
  };
}

export class LevelManager {
  private levels: SSTableMeta[][] = [[], [], [], []];
  private _nextId = 1;

  async load(): Promise<void> {
    try {
      const data = await fs.promises.readFile(MANIFEST_PATH, 'utf8');
      const manifest = JSON.parse(data) as {
        nextId: number;
        l0: ManifestEntry[];
        l1: ManifestEntry[];
        l2: ManifestEntry[];
        l3: ManifestEntry[];
      };
      this._nextId = manifest.nextId || 1;
      this.levels[0] = (manifest.l0 || []).map(entryToMeta);
      this.levels[1] = (manifest.l1 || []).map(entryToMeta);
      this.levels[2] = (manifest.l2 || []).map(entryToMeta);
      this.levels[3] = (manifest.l3 || []).map(entryToMeta);
    } catch {
      this.levels = [[], [], [], []];
      this._nextId = 1;
    }
  }

  async save(): Promise<void> {
    const manifest = {
      nextId: this._nextId,
      l0: this.levels[0].map(metaToEntry),
      l1: this.levels[1].map(metaToEntry),
      l2: this.levels[2].map(metaToEntry),
      l3: this.levels[3].map(metaToEntry),
    };
    const dir = path.dirname(MANIFEST_PATH);
    await fs.promises.mkdir(dir, { recursive: true });
    await fs.promises.writeFile(MANIFEST_PATH, JSON.stringify(manifest));
  }

  async addL0File(meta: SSTableMeta): Promise<void> {
    this.levels[0].push(meta);
    await this.save();
  }

  needsCompaction(): boolean {
    if (this.levels[0].length >= L0_MAX_FILES) return true;
    const l1Size = this.levels[1].reduce((s, m) => s + m.fileSize, 0);
    if (l1Size > L1_SIZE_LIMIT) return true;
    const l2Size = this.levels[2].reduce((s, m) => s + m.fileSize, 0);
    if (l2Size > L2_SIZE_LIMIT) return true;
    return false;
  }

  pickCompactionInputs(): CompactionInputs | null {
    if (this.levels[0].length >= L0_MAX_FILES) {
      // Compact all L0 + overlapping L1 files
      const l0Files = [...this.levels[0]];
      if (l0Files.length === 0) return null;

      let minKey = l0Files[0].minKey;
      let maxKey = l0Files[0].maxKey;
      for (const f of l0Files) {
        if (compareInternalKeys(f.minKey, minKey) < 0) minKey = f.minKey;
        if (compareInternalKeys(f.maxKey, maxKey) > 0) maxKey = f.maxKey;
      }

      const l1Overlap = this.getOverlappingFiles(1, minKey, maxKey);
      return { level: 0, inputs: [...l0Files, ...l1Overlap] };
    }

    const l1Size = this.levels[1].reduce((s, m) => s + m.fileSize, 0);
    if (l1Size > L1_SIZE_LIMIT && this.levels[1].length > 0) {
      const oldest = this.levels[1][0];
      const l2Overlap = this.getOverlappingFiles(2, oldest.minKey, oldest.maxKey);
      return { level: 1, inputs: [oldest, ...l2Overlap] };
    }

    const l2Size = this.levels[2].reduce((s, m) => s + m.fileSize, 0);
    if (l2Size > L2_SIZE_LIMIT && this.levels[2].length > 0) {
      const oldest = this.levels[2][0];
      const l3Overlap = this.getOverlappingFiles(3, oldest.minKey, oldest.maxKey);
      return { level: 2, inputs: [oldest, ...l3Overlap] };
    }

    return null;
  }

  async applyCompaction(
    level: number,
    inputs: SSTableMeta[],
    newFiles: SSTableMeta[]
  ): Promise<void> {
    const inputIds = new Set(inputs.map((m) => m.id));

    // Remove inputs from their levels
    for (let l = 0; l <= 3; l++) {
      this.levels[l] = this.levels[l].filter((m) => !inputIds.has(m.id));
    }

    // Add new files to level+1 (or level if compacting L0->L1)
    const targetLevel = level === 0 ? 1 : level + 1;
    for (const f of newFiles) {
      this.levels[Math.min(targetLevel, 3)].push(f);
    }

    // Sort non-L0 levels by minKey
    for (let l = 1; l <= 3; l++) {
      this.levels[l].sort((a, b) => compareInternalKeys(a.minKey, b.minKey));
    }

    // Delete input files
    for (const m of inputs) {
      try { await fs.promises.unlink(m.filename); } catch { /* ignore */ }
    }

    await this.save();
  }

  getOverlappingFiles(level: number, minKey: Buffer, maxKey: Buffer): SSTableMeta[] {
    return this.levels[level].filter((m) => {
      return (
        compareInternalKeys(m.maxKey, minKey) >= 0 &&
        compareInternalKeys(m.minKey, maxKey) <= 0
      );
    });
  }

  getL0Files(): SSTableMeta[] {
    // Return newest first (highest id first)
    return [...this.levels[0]].sort((a, b) => b.id - a.id);
  }

  getLevelFiles(level: number): SSTableMeta[] {
    return this.levels[level] || [];
  }

  getNextId(): number {
    return this._nextId++;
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
    // Delete all SSTable files
    for (const level of this.levels) {
      for (const m of level) {
        try { await fs.promises.unlink(m.filename); } catch { /* ignore */ }
      }
    }
    this.levels = [[], [], [], []];
    this._nextId = 1;
    await this.save();
  }
}
