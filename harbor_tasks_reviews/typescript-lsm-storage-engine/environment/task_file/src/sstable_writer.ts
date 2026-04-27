/**
 * Writes a sorted stream of entries to an SSTable file.
 * Binary format with data blocks, bloom filters, index block, and footer.
 */

import { SSTableMeta } from './types';

export interface WriteEntry {
  internalKey: Buffer;
  value: Buffer | null;
}

export class SSTableWriter {
  constructor(
    private _filename: string,
    private _id: number,
    private _level: number
  ) {}

  async write(_entries: WriteEntry[]): Promise<SSTableMeta> {
    void this._filename;
    void this._id;
    void this._level;
    throw new Error('not implemented');
  }
}
