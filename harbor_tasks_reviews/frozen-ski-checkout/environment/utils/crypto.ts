import { createHash, randomBytes } from 'crypto';

export function hashSha256(input: string): string {
  return createHash('sha256').update(input).digest('hex');
}

export function generateToken(lengthBytes = 32): string {
  return randomBytes(lengthBytes).toString('hex');
}

export function hashPassword(password: string, salt: string): string {
  return createHash('sha256').update(password + salt).digest('hex');
}
