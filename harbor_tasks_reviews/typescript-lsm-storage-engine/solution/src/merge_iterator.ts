/**
 * Merges N sorted SSTable iterators into a single sorted stream.
 */

import { SSTIterator } from './sstable_reader';
import { compareInternalKeys } from './comparator';

interface HeapEntry {
  iter: SSTIterator;
  priority: number; // lower = higher priority (for L0: higher id = lower number = higher priority)
}

export class MergeIterator {
  private heap: HeapEntry[] = [];
  private initialized = false;

  constructor(private iterators: { iter: SSTIterator; priority: number }[]) {}

  private heapify(): void {
    for (const { iter, priority } of this.iterators) {
      if (iter.valid()) {
        this.heap.push({ iter, priority });
      }
    }
    this.sortHeap();
    this.initialized = true;
  }

  private sortHeap(): void {
    this.heap.sort((a, b) => {
      const cmp = compareInternalKeys(a.iter.key(), b.iter.key());
      if (cmp !== 0) return cmp;
      return a.priority - b.priority; // lower priority number = comes first
    });
  }

  seekToFirst(): void {
    for (const { iter } of this.iterators) {
      iter.seekToFirst();
    }
    this.heap = [];
    this.initialized = false;
    this.heapify();
  }

  next(): void {
    if (!this.initialized) this.heapify();
    if (this.heap.length === 0) return;

    const top = this.heap[0];
    top.iter.next();

    if (!top.iter.valid()) {
      this.heap.shift();
    } else {
      this.heap.shift();
      this.heap.push(top);
    }
    this.sortHeap();
  }

  valid(): boolean {
    if (!this.initialized) this.heapify();
    return this.heap.length > 0;
  }

  key(): Buffer {
    if (!this.initialized) this.heapify();
    if (this.heap.length === 0) throw new Error('MergeIterator not valid');
    return this.heap[0].iter.key();
  }

  value(): Buffer | null {
    if (!this.initialized) this.heapify();
    if (this.heap.length === 0) throw new Error('MergeIterator not valid');
    return this.heap[0].iter.value();
  }
}
