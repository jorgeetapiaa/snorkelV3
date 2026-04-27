/**
 * Comparator for internal LSM keys.
 * Sort order: user key ASC, sequence number DESC, type ASC.
 */

export function compareInternalKeys(_a: Buffer, _b: Buffer): number {
  throw new Error('not implemented');
}

export function compareUserKeys(_a: Buffer, _b: Buffer): number {
  throw new Error('not implemented');
}
