/**
 * Monotonically increasing sequence number generator.
 */

export class SequenceNumberGenerator {
  private current = 0;

  next(): number {
    return ++this.current;
  }

  peek(): number {
    return this.current;
  }

  reset(): void {
    this.current = 0;
  }

  advanceTo(_n: number): void {
    throw new Error('not implemented');
  }
}
