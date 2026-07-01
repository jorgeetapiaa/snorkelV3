interface CacheEntry<T> { value: T; expiresAt: number; }

export class CacheService {
  private store = new Map<string, CacheEntry<unknown>>();

  constructor(private readonly defaultTtlMs = 60_000) {}

  get<T>(key: string): T | null {
    const entry = this.store.get(key) as CacheEntry<T> | undefined;
    if (!entry) return null;
    if (Date.now() > entry.expiresAt) { this.store.delete(key); return null; }
    return entry.value;
  }

  set<T>(key: string, value: T, ttlMs?: number): void {
    this.store.set(key, { value, expiresAt: Date.now() + (ttlMs ?? this.defaultTtlMs) });
  }

  invalidate(key: string): void { this.store.delete(key); }

  invalidatePattern(prefix: string): void {
    for (const key of this.store.keys()) {
      if (key.startsWith(prefix)) this.store.delete(key);
    }
  }

  getOrSet<T>(key: string, loader: () => T, ttlMs?: number): T {
    const cached = this.get<T>(key);
    if (cached !== null) return cached;
    const value = loader();
    this.set(key, value, ttlMs);
    return value;
  }
}
