/**
 * Reads an SSTable file. Loads index and bloom filters on open.
 * Supports point lookups and full iteration.
 */

import * as fs from 'fs';
import { SSTableMeta } from './types';
import { Stats } from './stats';
import { BloomFilter } from './bloom_filter';
import { BlockIterator } from './block_iterator';
import { compareInternalKeys } from './comparator';
import { encodeInternalKey, decodeInternalKey, extractUserKey } from './key_encoder';
import { decodeValue } from './value_encoder';

interface IndexEntry {
  lastKey: Buffer;
  offset: number;
  size: number;
  blockIndex: number;
}

export interface SSTIterator {
  seekToFirst(): void;
  seek(target: Buffer): void;
  next(): void;
  valid(): boolean;
  key(): Buffer;
  value(): Buffer | null;
}

export class SSTableReader {
  private bloomFilters: BloomFilter[] = [];
  private indexEntries: IndexEntry[] = [];
  private fileData: Buffer | null = null;
  private numDataBlocks = 0;

  constructor(
    private meta: SSTableMeta,
    private stats: Stats
  ) {}

  async open(): Promise<void> {
    this.fileData = await fs.promises.readFile(this.meta.filename);
    const data = this.fileData;

    // Read footer (last 32 bytes)
    const footerOffset = data.length - 32;
    const bloomOffsetHigh = data.readUInt32BE(footerOffset);
    const bloomOffsetLow = data.readUInt32BE(footerOffset + 4);
    const bloomOffset = bloomOffsetHigh * 0x100000000 + (bloomOffsetLow >>> 0);
    const indexOffsetHigh = data.readUInt32BE(footerOffset + 8);
    const indexOffsetLow = data.readUInt32BE(footerOffset + 12);
    const indexOffset = indexOffsetHigh * 0x100000000 + (indexOffsetLow >>> 0);
    this.numDataBlocks = data.readUInt32BE(footerOffset + 16);

    // Parse bloom filter block
    let bfOffset = bloomOffset;
    const numFilters = data.readUInt32BE(bfOffset); bfOffset += 4;
    for (let i = 0; i < numFilters; i++) {
      const filterLen = data.readUInt32BE(bfOffset); bfOffset += 4;
      const filterBuf = Buffer.from(data.slice(bfOffset, bfOffset + filterLen));
      bfOffset += filterLen;
      this.bloomFilters.push(BloomFilter.deserialize(filterBuf));
    }

    // Parse index block
    let idxOffset = indexOffset;
    const numIdx = data.readUInt32BE(idxOffset); idxOffset += 4;
    for (let i = 0; i < numIdx; i++) {
      const keyLen = data.readUInt32BE(idxOffset); idxOffset += 4;
      const lastKey = Buffer.from(data.slice(idxOffset, idxOffset + keyLen)); idxOffset += keyLen;
      const offHigh = data.readUInt32BE(idxOffset);
      const offLow = data.readUInt32BE(idxOffset + 4);
      idxOffset += 8;
      const offset = offHigh * 0x100000000 + (offLow >>> 0);
      const size = data.readUInt32BE(idxOffset); idxOffset += 4;
      this.indexEntries.push({ lastKey, offset, size, blockIndex: i });
    }
  }

  mightContain(userKeyBytes: Buffer): boolean {
    this.stats.bloom_queries++;
    for (const bf of this.bloomFilters) {
      if (bf.mightContain(userKeyBytes)) {
        this.stats.bloom_hits++;
        return true;
      }
    }
    return false;
  }

  private readBlock(index: number): BlockIterator {
    if (this.fileData === null) throw new Error('SSTable not open');
    const ie = this.indexEntries[index];
    const blockBuf = this.fileData.slice(ie.offset, ie.offset + ie.size);
    return new BlockIterator(blockBuf);
  }

  async get(
    userKey: string,
    readSeq: number
  ): Promise<{ value: string; seq: number } | null> {
    const userKeyBytes = Buffer.from(userKey, 'utf8');

    if (!this.mightContain(userKeyBytes)) {
      return null;
    }

    // Seek to the internal key with the given sequence
    const seekKey = encodeInternalKey(userKey, readSeq, 0);

    // Binary search index for first block whose lastKey >= seekKey
    // (since lastKey is the largest key in the block)
    let lo = 0;
    let hi = this.indexEntries.length - 1;
    let blockIdx = -1;

    // Find first block where lastKey >= seekKey
    let left = 0;
    let right = this.indexEntries.length - 1;
    while (left <= right) {
      const mid = (left + right) >>> 1;
      if (compareInternalKeys(this.indexEntries[mid].lastKey, seekKey) < 0) {
        left = mid + 1;
      } else {
        blockIdx = mid;
        right = mid - 1;
      }
    }
    void lo; void hi;

    if (blockIdx === -1) return null;

    const blockIter = this.readBlock(blockIdx);
    blockIter.seek(seekKey);

    while (blockIter.valid()) {
      const ik = blockIter.key();
      const decoded = decodeInternalKey(ik);
      if (decoded.userKey !== userKey) break;
      if (decoded.seq > readSeq) {
        blockIter.next();
        continue;
      }
      if (decoded.type === 1) return null; // tombstone
      const valBuf = blockIter.value();
      if (valBuf === null) return null;
      return { value: decodeValue(valBuf), seq: decoded.seq };
    }

    return null;
  }

  iterator(): SSTIterator {
    if (this.fileData === null) throw new Error('SSTable not open');
    const indexEntries = this.indexEntries;
    const readBlock = (i: number) => this.readBlock(i);
    const numBlocks = this.numDataBlocks;

    let currentBlockIdx = -1;
    let currentIter: BlockIterator | null = null;

    const loadBlock = (i: number) => {
      currentBlockIdx = i;
      currentIter = readBlock(i);
      currentIter.seekToFirst();
    };

    return {
      seekToFirst() {
        if (numBlocks === 0) {
          currentBlockIdx = -1;
          currentIter = null;
          return;
        }
        loadBlock(0);
      },
      seek(target: Buffer) {
        // Find block
        let blockIdx = -1;
        let left = 0;
        let right = indexEntries.length - 1;
        while (left <= right) {
          const mid = (left + right) >>> 1;
          if (compareInternalKeys(indexEntries[mid].lastKey, target) < 0) {
            left = mid + 1;
          } else {
            blockIdx = mid;
            right = mid - 1;
          }
        }
        if (blockIdx === -1) {
          currentBlockIdx = numBlocks;
          currentIter = null;
          return;
        }
        loadBlock(blockIdx);
        currentIter!.seek(target);
        // If current block is exhausted, move to next
        while (currentIter !== null && !currentIter.valid()) {
          currentBlockIdx++;
          if (currentBlockIdx >= numBlocks) {
            currentIter = null;
            break;
          }
          loadBlock(currentBlockIdx);
        }
      },
      next() {
        if (currentIter === null) return;
        currentIter.next();
        if (!currentIter.valid()) {
          currentBlockIdx++;
          if (currentBlockIdx >= numBlocks) {
            currentIter = null;
            return;
          }
          loadBlock(currentBlockIdx);
        }
      },
      valid() {
        return currentIter !== null && currentIter.valid();
      },
      key() {
        if (currentIter === null || !currentIter.valid()) throw new Error('not valid');
        return currentIter.key();
      },
      value() {
        if (currentIter === null || !currentIter.valid()) throw new Error('not valid');
        return currentIter.value();
      },
    };
  }

  async close(): Promise<void> {
    this.fileData = null;
  }

  getUserKeyBytes(internalKey: Buffer): Buffer {
    return extractUserKey(internalKey);
  }
}
