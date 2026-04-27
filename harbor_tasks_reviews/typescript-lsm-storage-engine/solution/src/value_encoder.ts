/**
 * Value encoding utilities for LSM storage.
 */

export function encodeValue(value: string): Buffer {
  return Buffer.from(value, 'utf8');
}

export function decodeValue(buf: Buffer): string {
  return buf.toString('utf8');
}
