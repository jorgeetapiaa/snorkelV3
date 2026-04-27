/**
 * Merges N sorted SSTable iterators into a single sorted stream.
 * L0 iterators are ordered by SSTable id (newest first).
 */

import { SSTIterator } from './sstable_reader';

export class MergeIterator {
  constructor(private _iterators: SSTIterator[]) {}

  seekToFirst(): void {
    void this._iterators;
    throw new Error('not implemented');
  }

  next(): void {
    throw new Error('not implemented');
  }

  valid(): boolean {
    throw new Error('not implemented');
  }

  key(): Buffer {
    throw new Error('not implemented');
  }

  value(): Buffer | null {
    throw new Error('not implemented');
  }
}
