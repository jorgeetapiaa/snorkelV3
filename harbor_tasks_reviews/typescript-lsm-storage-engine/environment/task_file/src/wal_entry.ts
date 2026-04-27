/**
 * WAL entry serialization/deserialization.
 * Format: [type:1][key_len:4][key:key_len][val_len:4][val:val_len][seq:4]
 */

export const WAL_TYPE_PUT = 0;
export const WAL_TYPE_DELETE = 1;

export interface WalEntry {
  type: 0 | 1;
  key: string;
  value: string;
  seq: number;
}

export function encodeWalEntry(_entry: WalEntry): Buffer {
  throw new Error('not implemented');
}

export function decodeWalEntries(_buf: Buffer): WalEntry[] {
  throw new Error('not implemented');
}
