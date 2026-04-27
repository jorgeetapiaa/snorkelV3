/**
 * Comparator for internal LSM keys.
 * Sort order: user key ASC, sequence number DESC, type ASC.
 */

export function compareInternalKeys(a: Buffer, b: Buffer): number {
  const aSep = a.indexOf(0x00);
  const bSep = b.indexOf(0x00);
  const aUserKey = a.slice(0, aSep);
  const bUserKey = b.slice(0, bSep);
  const cmp = aUserKey.compare(bUserKey);
  if (cmp !== 0) return cmp;
  // Sequence number descending (higher seq = newer)
  const aSeqHigh = a.readUInt32BE(aSep + 1);
  const aSeqLow = a.readUInt32BE(aSep + 5);
  const bSeqHigh = b.readUInt32BE(bSep + 1);
  const bSeqLow = b.readUInt32BE(bSep + 5);
  if (aSeqHigh !== bSeqHigh) return bSeqHigh - aSeqHigh;
  const aSeqLowU = aSeqLow >>> 0;
  const bSeqLowU = bSeqLow >>> 0;
  if (aSeqLowU !== bSeqLowU) return bSeqLowU > aSeqLowU ? 1 : -1;
  return (a[aSep + 9] || 0) - (b[bSep + 9] || 0);
}

export function compareUserKeys(a: Buffer, b: Buffer): number {
  return a.compare(b);
}
