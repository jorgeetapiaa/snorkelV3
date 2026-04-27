/**
 * Reads an SSTable file. Loads index and bloom filters on open.
 * Supports point lookups and full iteration.
 */

import { SSTableMeta } from './types';
import { Stats } from './stats';

export interface SSTIterator {
  seekToFirst(): void;
  seek(target: Buffer): void;
  next(): void;
  valid(): boolean;
  key(): Buffer;
  value(): Buffer | null;
}

export class SSTableReader {
  constructor(
    private _meta: SSTableMeta,
    private _stats: Stats
  ) {}

  async open(): Promise<void> {
    void this._meta;
    void this._stats;
    throw new Error('not implemented');
  }

  mightContain(_userKeyBytes: Buffer): boolean {
    throw new Error('not implemented');
  }

  async get(
    _userKey: string,
    _readSeq: number
  ): Promise<{ value: string; seq: number } | null> {
    throw new Error('not implemented');
  }

  iterator(): SSTIterator {
    throw new Error('not implemented');
  }

  async close(): Promise<void> {
    // no-op stub
  }
}
