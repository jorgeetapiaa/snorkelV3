import { describe, it, expect, beforeEach } from 'vitest';
import { CacheService } from '../services/CacheService.js';

describe('CacheService', () => {
  let cache: CacheService;
  beforeEach(() => { cache = new CacheService(1000); });

  it('returns null for missing key', () => {
    expect(cache.get('missing')).toBeNull();
  });

  it('returns cached value', () => {
    cache.set('key', 'value');
    expect(cache.get('key')).toBe('value');
  });

  it('getOrSet caches null values (not a miss)', () => {
    let calls = 0;
    cache.set('key', null);
    cache.getOrSet('key', () => { calls++; return 'loaded'; });

    expect(calls).toBe(1);
  });

  it('invalidates by prefix', () => {
    cache.set('user:1', 'a');
    cache.set('user:2', 'b');
    cache.set('event:1', 'c');
    cache.invalidatePattern('user:');
    expect(cache.get('user:1')).toBeNull();
    expect(cache.get('user:2')).toBeNull();
    expect(cache.get('event:1')).toBe('c');
  });
});
