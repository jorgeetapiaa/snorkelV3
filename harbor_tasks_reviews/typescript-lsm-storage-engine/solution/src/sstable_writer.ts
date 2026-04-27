/**
 * Writes a sorted stream of entries to an SSTable file.
 * Binary format with data blocks, bloom filters, index block, and footer.
 */

import * as fs from 'fs';
import { SSTableMeta } from './types';
import { BlockBuilder } from './block_builder';
import { BloomFilter } from './bloom_filter';
import { extractUserKey } from './key_encoder';

export interface WriteEntry {
  internalKey: Buffer;
  value: Buffer | null;
}

const SST_MAGIC = Buffer.from('LSMENGN', 'ascii'); // 7 bytes, padded to 8

export class SSTableWriter {
  constructor(
    private filename: string,
    private id: number,
    private level: number
  ) {}

  async write(entries: WriteEntry[]): Promise<SSTableMeta> {
    if (entries.length === 0) {
      throw new Error('Cannot write empty SSTable');
    }

    const dataBlocks: Buffer[] = [];
    const bloomFilters: BloomFilter[] = [];
    const indexEntries: { lastKey: Buffer; offset: number; size: number }[] = [];

    let currentBlock = new BlockBuilder();
    let currentFilter = new BloomFilter(64, 0.01);
    let fileOffset = 0;

    const flushBlock = () => {
      const blockBuf = currentBlock.finish();
      const lastKey = currentBlock.lastKey()!;
      indexEntries.push({ lastKey, offset: fileOffset, size: blockBuf.length });
      fileOffset += blockBuf.length;
      dataBlocks.push(blockBuf);
      bloomFilters.push(currentFilter);
      currentBlock = new BlockBuilder();
      currentFilter = new BloomFilter(64, 0.01);
    };

    for (const entry of entries) {
      currentBlock.add(entry.internalKey, entry.value);
      currentFilter.add(extractUserKey(entry.internalKey));
      if (currentBlock.isFull()) {
        flushBlock();
      }
    }
    if (!currentBlock.isEmpty()) {
      flushBlock();
    }

    // Bloom filter block
    const bloomOffset = fileOffset;
    const filterParts: Buffer[] = [];
    const numFiltersBuf = Buffer.allocUnsafe(4);
    numFiltersBuf.writeUInt32BE(bloomFilters.length, 0);
    filterParts.push(numFiltersBuf);
    for (const bf of bloomFilters) {
      const serialized = bf.serialize();
      const lenBuf = Buffer.allocUnsafe(4);
      lenBuf.writeUInt32BE(serialized.length, 0);
      filterParts.push(lenBuf);
      filterParts.push(serialized);
    }
    const bloomBlock = Buffer.concat(filterParts);
    fileOffset += bloomBlock.length;

    // Index block
    const indexOffset = fileOffset;
    const indexParts: Buffer[] = [];
    const numIdxBuf = Buffer.allocUnsafe(4);
    numIdxBuf.writeUInt32BE(indexEntries.length, 0);
    indexParts.push(numIdxBuf);
    for (const ie of indexEntries) {
      const keyLenBuf = Buffer.allocUnsafe(4);
      keyLenBuf.writeUInt32BE(ie.lastKey.length, 0);
      indexParts.push(keyLenBuf);
      indexParts.push(ie.lastKey);
      // offset as two uint32BE
      const offHigh = Math.floor(ie.offset / 0x100000000);
      const offLow = ie.offset >>> 0;
      const offBuf = Buffer.allocUnsafe(8);
      offBuf.writeUInt32BE(offHigh, 0);
      offBuf.writeUInt32BE(offLow, 4);
      indexParts.push(offBuf);
      const szBuf = Buffer.allocUnsafe(4);
      szBuf.writeUInt32BE(ie.size, 0);
      indexParts.push(szBuf);
    }
    const indexBlock = Buffer.concat(indexParts);

    // Footer (32 bytes)
    // [bloom_offset: 8][index_offset: 8][num_data_blocks: 4][magic: 8][padding: 4]
    const footer = Buffer.alloc(32, 0);
    footer.writeUInt32BE(Math.floor(bloomOffset / 0x100000000), 0);
    footer.writeUInt32BE(bloomOffset >>> 0, 4);
    footer.writeUInt32BE(Math.floor(indexOffset / 0x100000000), 8);
    footer.writeUInt32BE(indexOffset >>> 0, 12);
    footer.writeUInt32BE(dataBlocks.length, 16);
    // Magic: 'LSMENGN' = 7 bytes, pad with 0
    SST_MAGIC.copy(footer, 20);
    footer[27] = 0x00;
    // padding bytes 28-31 = 0

    // Write file
    const allParts = [...dataBlocks, bloomBlock, indexBlock, footer];
    const fileData = Buffer.concat(allParts);
    await fs.promises.writeFile(this.filename, fileData);

    const minKey = entries[0].internalKey;
    const maxKey = entries[entries.length - 1].internalKey;

    return {
      id: this.id,
      filename: this.filename,
      minKey: Buffer.from(minKey),
      maxKey: Buffer.from(maxKey),
      fileSize: fileData.length,
      level: this.level,
    };
  }
}
