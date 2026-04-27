/**
 * MemTable: in-memory write buffer backed by a skip list.
 * Flushed to L0 SSTable when size exceeds threshold.
 */

import { SkipList, SkipListIterator } from './skiplist';
import { encodeInternalKey, decodeInternalKey, extractUserKey } from './key_encoder';
import { encodeValue, decodeValue } from './value_encoder';
import { compareInternalKeys } from './comparator';

export const MEMTABLE_SIZE_THRESHOLD = 4 * 1024 * 1024;

export class MemTable {
  private skipList = new SkipList();
  private _sizeBytes = 0;

  put(userKey: string, value: string, seq: number): void {
    const internalKey = encodeInternalKey(userKey, seq, 0);
    const valueBytes = encodeValue(value);
    this.skipList.insert({ internalKey, value: valueBytes });
    this._sizeBytes += internalKey.length + valueBytes.length;
  }

  delete(userKey: string, seq: number): void {
    const internalKey = encodeInternalKey(userKey, seq, 1);
    this.skipList.insert({ internalKey, value: null });
    this._sizeBytes += internalKey.length;
  }

  get(userKey: string, readSeq: number): { value: string; seq: number } | null {
    // Seek to encodeInternalKey(userKey, readSeq, 0) — largest seq <= readSeq for this user key
    const seekKey = encodeInternalKey(userKey, readSeq, 0);
    const iter = this.skipList.iterator();
    iter.seek(seekKey);

    // The iterator is at first key >= seekKey.
    // Due to comparator (seq DESC), higher seqs come first for same userKey.
    // seekKey has readSeq; we want the first entry with this userKey and seq <= readSeq.
    // After seek, cursor points to first key >= seekKey.
    // Since seq DESC, entries for same userKey are ordered: maxSeq first, minSeq last.
    // seekKey encodes readSeq as DESC priority, so keys with seq > readSeq sort BEFORE seekKey.
    // Therefore iter now points to first key with seq <= readSeq for this userKey (or next userKey).

    if (!iter.valid()) return null;

    const ikBuf = iter.key();
    const decoded = decodeInternalKey(ikBuf);

    if (decoded.userKey !== userKey) return null;
    if (decoded.seq > readSeq) return null;

    if (decoded.type === 1) return null; // tombstone
    const valBuf = iter.value();
    if (valBuf === null) return null;
    return { value: decodeValue(valBuf), seq: decoded.seq };
  }

  scan(startKey: string | undefined, endKey: string | undefined, readSeq: number): Map<string, { value: string | null; seq: number }> {
    const result = new Map<string, { value: string | null; seq: number }>();
    const iter = this.skipList.iterator();

    if (startKey !== undefined) {
      const seekBuf = encodeInternalKey(startKey, readSeq, 0);
      iter.seek(seekBuf);
    } else {
      iter.seekToFirst();
    }

    let lastUserKey: string | null = null;

    while (iter.valid()) {
      const ikBuf = iter.key();
      const decoded = decodeInternalKey(ikBuf);

      if (decoded.seq > readSeq) {
        iter.next();
        continue;
      }

      if (endKey !== undefined && decoded.userKey >= endKey) break;

      // Skip if we already found a newer version of this key
      if (decoded.userKey === lastUserKey) {
        iter.next();
        continue;
      }

      lastUserKey = decoded.userKey;

      if (decoded.type === 1) {
        // tombstone — key is deleted
        result.set(decoded.userKey, { value: null, seq: decoded.seq });
      } else {
        const valBuf = iter.value();
        result.set(decoded.userKey, {
          value: valBuf !== null ? decodeValue(valBuf) : null,
          seq: decoded.seq,
        });
      }

      iter.next();
    }

    return result;
  }

  iterator(): SkipListIterator {
    return this.skipList.iterator();
  }

  size(): number {
    return this._sizeBytes;
  }

  estimatedEntries(): number {
    return this.skipList.size();
  }

  isFull(): boolean {
    return this._sizeBytes >= MEMTABLE_SIZE_THRESHOLD;
  }

  // For sorting: compare two entries by internal key
  compareKeys(a: Buffer, b: Buffer): number {
    return compareInternalKeys(a, b);
  }

  extractUserKeyStr(internalKey: Buffer): string {
    return extractUserKey(internalKey).toString('utf8');
  }
}
