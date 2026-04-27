/**
 * Write-Ahead Log for crash recovery.
 * Binary append-only log at /tmp/lsmdb/wal.log.
 */

import * as fs from 'fs';
import * as path from 'path';
import { WalEntry, encodeWalEntry, decodeWalEntries } from './wal_entry';

export const WAL_PATH = '/tmp/lsmdb/wal.log';

export class WAL {
  private fd: number | null = null;

  async open(): Promise<void> {
    const dir = path.dirname(WAL_PATH);
    await fs.promises.mkdir(dir, { recursive: true });
    this.fd = fs.openSync(WAL_PATH, 'a+');
  }

  async append(entry: WalEntry): Promise<void> {
    if (this.fd === null) throw new Error('WAL not open');
    const buf = encodeWalEntry(entry);
    await fs.promises.appendFile(WAL_PATH, buf);
  }

  async replay(): Promise<WalEntry[]> {
    try {
      const data = await fs.promises.readFile(WAL_PATH);
      return decodeWalEntries(data);
    } catch {
      return [];
    }
  }

  async truncate(): Promise<void> {
    if (this.fd !== null) {
      fs.closeSync(this.fd);
      this.fd = null;
    }
    await fs.promises.writeFile(WAL_PATH, Buffer.alloc(0));
    this.fd = fs.openSync(WAL_PATH, 'a+');
  }

  async close(): Promise<void> {
    if (this.fd !== null) {
      fs.closeSync(this.fd);
      this.fd = null;
    }
  }
}
