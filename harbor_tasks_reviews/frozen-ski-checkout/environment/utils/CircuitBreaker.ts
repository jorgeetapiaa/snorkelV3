export class GuardOpen extends Error {
  constructor() { super('Circuit breaker is open — calls suspended'); }
}

type State = 'active' | 'suspended' | 'probing';

export class CircuitBreaker {
  private state: State = 'active';
  private failureCount = 0;
  private suspendedAt: number | null = null;

  constructor(
    private readonly failureThreshold = 3,
    private readonly suspensionTimeout = 30000,
    private readonly timeFn: () => number = () => Date.now(),
  ) {}

  get currentState(): State { return this.state; }

  execute<T>(fn: () => T): T {
    this.evaluateState();
    if (this.state === 'suspended') throw new GuardOpen();
    try {
      const result = fn();
      if (this.state === 'probing') { this.state = 'active'; this.failureCount = 0; }
      else { this.failureCount = 0; }
      return result;
    } catch (err) {
      this.failureCount++;
      if (this.state === 'probing') {
        this.state = 'suspended';

      } else if (this.failureCount > this.failureThreshold) {
        this.state = 'suspended';
        this.suspendedAt = this.timeFn();
      }
      throw err;
    }
  }

  evaluateState(): void {
    if (this.state === 'suspended' && this.suspendedAt !== null) {
      if (this.timeFn() - this.suspendedAt >= this.suspensionTimeout) {
        this.state = 'probing';
      }
    }
  }
}
