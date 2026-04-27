/**
 * Write-Ahead Log for crash recovery.
 * Binary append-only log at /tmp/lsmdb/wal.log.
 */

import { WalEntry } from './wal_entry';

export const WAL_PATH = '/tmp/lsmdb/wal.log';

export class WAL {
  async open(): Promise<void> {
    throw new Error('not implemented');
  }

  async append(_entry: WalEntry): Promise<void> {
    throw new Error('not implemented');
  }

  async replay(): Promise<WalEntry[]> {
    throw new Error('not implemented');
  }

  async truncate(): Promise<void> {
    throw new Error('not implemented');
  }

  async close(): Promise<void> {
    throw new Error('not implemented');
  }
}
