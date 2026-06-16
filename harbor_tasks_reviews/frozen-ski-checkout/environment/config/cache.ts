export const cacheConfig = {
  defaultTtlMs: 60_000,
  maxEntries: 1000,
  keyPrefix: 'bp:',
  evictionPolicy: 'lru' as const,
  staleWhileRevalidateMs: 5_000,
  warmupOnStart: false,
  compressionThresholdBytes: 1024,
};

export type CacheEvictionPolicy = 'lru' | 'lfu' | 'fifo';
