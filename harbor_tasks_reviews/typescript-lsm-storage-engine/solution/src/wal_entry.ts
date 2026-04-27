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

export function encodeWalEntry(entry: WalEntry): Buffer {
  const keyBuf = Buffer.from(entry.key, 'utf8');
  const valBuf = entry.type === WAL_TYPE_PUT ? Buffer.from(entry.value, 'utf8') : Buffer.alloc(0);
  const total = 1 + 4 + keyBuf.length + 4 + valBuf.length + 4;
  const buf = Buffer.allocUnsafe(total);
  let offset = 0;
  buf[offset++] = entry.type;
  buf.writeUInt32BE(keyBuf.length, offset); offset += 4;
  keyBuf.copy(buf, offset); offset += keyBuf.length;
  buf.writeUInt32BE(valBuf.length, offset); offset += 4;
  valBuf.copy(buf, offset); offset += valBuf.length;
  buf.writeUInt32BE(entry.seq >>> 0, offset);
  return buf;
}

export function decodeWalEntries(buf: Buffer): WalEntry[] {
  const entries: WalEntry[] = [];
  let offset = 0;
  while (offset < buf.length) {
    if (offset + 1 + 4 > buf.length) break;
    const type = buf[offset] as 0 | 1;
    offset++;
    const keyLen = buf.readUInt32BE(offset); offset += 4;
    if (offset + keyLen + 4 > buf.length) break;
    const key = buf.slice(offset, offset + keyLen).toString('utf8'); offset += keyLen;
    const valLen = buf.readUInt32BE(offset); offset += 4;
    if (offset + valLen + 4 > buf.length) break;
    const value = buf.slice(offset, offset + valLen).toString('utf8'); offset += valLen;
    const seq = buf.readUInt32BE(offset); offset += 4;
    entries.push({ type, key, value, seq });
  }
  return entries;
}
