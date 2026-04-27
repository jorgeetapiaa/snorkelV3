/**
 * Internal key encoding for LSM tree MVCC.
 * Format: [user_key][0x00][seq_high_32BE][seq_low_32BE][type_byte]
 */

export function encodeInternalKey(_userKey: string, _seq: number, _type: 0 | 1): Buffer {
  throw new Error('not implemented');
}

export function decodeInternalKey(_buf: Buffer): { userKey: string; seq: number; type: 0 | 1 } {
  throw new Error('not implemented');
}

export function extractUserKey(_internalKey: Buffer): Buffer {
  throw new Error('not implemented');
}
