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
  private head: LRUNode<K, V> | null = null; // most recent
  private tail: LRUNode<K, V> | null = null; // least recent

  constructor(capacity: number) {
    this.capacity = capacity;
  }

  private detach(node: LRUNode<K, V>): void {
    if (node.prev) node.prev.next = node.next;
    else this.head = node.next;
    if (node.next) node.next.prev = node.prev;
    else this.tail = node.prev;
    node.prev = null;
    node.next = null;
  }

  private prepend(node: LRUNode<K, V>): void {
    node.next = this.head;
    node.prev = null;
    if (this.head) this.head.prev = node;
    this.head = node;
    if (this.tail === null) this.tail = node;
  }

  get(key: K): V | undefined {
    const node = this.map.get(key);
    if (node === undefined) return undefined;
    this.detach(node);
    this.prepend(node);
    return node.value;
  }

  // Returns evicted key if capacity exceeded
  put(key: K, value: V): K | undefined {
    let evictedKey: K | undefined;
    const existing = this.map.get(key);
    if (existing !== undefined) {
      existing.value = value;
      this.detach(existing);
      this.prepend(existing);
      return undefined;
    }

    const node: LRUNode<K, V> = { key, value, prev: null, next: null };
    this.map.set(key, node);
    this.prepend(node);

    if (this.map.size > this.capacity) {
      // Evict LRU (tail)
      const evict = this.tail!;
      this.detach(evict);
      this.map.delete(evict.key);
      evictedKey = evict.key;
    }

    return evictedKey;
  }

  delete(key: K): boolean {
    const node = this.map.get(key);
    if (node === undefined) return false;
    this.detach(node);
    this.map.delete(key);
    return true;
  }

  size(): number {
    return this.map.size;
  }
}
