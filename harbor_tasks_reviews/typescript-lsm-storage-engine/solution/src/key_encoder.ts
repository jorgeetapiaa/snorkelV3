/**
 * Internal key encoding for LSM tree MVCC.
 * Format: [user_key bytes][0x00][seq_high_32BE][seq_low_32BE][type_byte]
 * type: 0x00 = value, 0xFF = tombstone
 */

export function encodeInternalKey(userKey: string, seq: number, type: 0 | 1): Buffer {
  const keyBytes = Buffer.from(userKey, 'utf8');
  const buf = Buffer.allocUnsafe(keyBytes.length + 1 + 8 + 1);
  keyBytes.copy(buf, 0);
  buf[keyBytes.length] = 0x00;
  buf.writeUInt32BE(Math.floor(seq / 0x100000000), keyBytes.length + 1);
  buf.writeUInt32BE(seq >>> 0, keyBytes.length + 5);
  buf[keyBytes.length + 9] = type === 0 ? 0x00 : 0xff;
  return buf;
}

export function decodeInternalKey(buf: Buffer): { userKey: string; seq: number; type: 0 | 1 } {
  const sep = buf.indexOf(0x00);
  const userKey = buf.slice(0, sep).toString('utf8');
  const seqHigh = buf.readUInt32BE(sep + 1);
  const seqLow = buf.readUInt32BE(sep + 5);
  const seq = seqHigh * 0x100000000 + (seqLow >>> 0);
  const type: 0 | 1 = buf[sep + 9] === 0xff ? 1 : 0;
  return { userKey, seq, type };
}

export function extractUserKey(internalKey: Buffer): Buffer {
  const sep = internalKey.indexOf(0x00);
  return internalKey.slice(0, sep);
}
