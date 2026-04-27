/**
 * Generic LRU cache backed by doubly-linked list + hashmap.
 */

interface LRUNode<K, V> {
  key: K;
  value: V;
  prev: LRUNode<K, V> | null;
  next: LRUNode<K, V> | null;
}

export class LRUCache<K, V> {
  private capacity: number;
  private map: Map<K, LRUNode<K, V>> = new Map();
  private head: LRUNode<K, V> | null = null;
  private tail: LRUNode<K, V> | null = null;

  constructor(capacity: number) {
    this.capacity = capacity;
  }

  get(_key: K): V | undefined {
    void this.head;
    void this.tail;
    void this.map;
    void this.capacity;
    throw new Error('not implemented');
  }

  put(_key: K, _value: V): K | undefined {
    throw new Error('not implemented');
  }

  delete(_key: K): boolean {
    throw new Error('not implemented');
  }

  size(): number {
    return this.map.size;
  }
}
