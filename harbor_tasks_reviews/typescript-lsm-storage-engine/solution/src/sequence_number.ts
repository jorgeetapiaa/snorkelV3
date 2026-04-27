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

  advanceTo(n: number): void {
    if (n > this.current) this.current = n;
  }
}
