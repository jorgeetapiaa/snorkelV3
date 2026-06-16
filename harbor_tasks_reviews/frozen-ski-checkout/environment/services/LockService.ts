import type { LeaseInfo } from '../models/LeaseInfo.js';
import { BusinessRuleError } from '../types/errors.js';

export class LockService {
  private leases = new Map<string, LeaseInfo>();
  private debounce = new Map<string, Date>();

  constructor(
    private readonly debounceSeconds = 30,
    private readonly timeFn: () => Date = () => new Date(),
  ) {}

  acquire(resourceId: string, ownerId: string, ttlSeconds: number): LeaseInfo {
    const now = this.timeFn();
    const key = `${resourceId}:${ownerId}`;
    const until = this.debounce.get(key);
    if (until && now < until) throw new BusinessRuleError(`Owner '${ownerId}' is debounced on '${resourceId}'`);

    const existing = this.leases.get(resourceId);
    if (existing && now <= existing.expiresAt) {
      this.debounce.set(key, new Date(now.getTime() + this.debounceSeconds * 1000));
      throw new BusinessRuleError(`Resource '${resourceId}' is already locked`);
    }

    const lease: LeaseInfo = { resourceId, ownerId, acquiredAt: now, expiresAt: new Date(now.getTime() + ttlSeconds * 1000), renewalCount: 0 };
    this.leases.set(resourceId, lease);
    this.debounce.delete(key);
    return lease;
  }

  release(resourceId: string, ownerId: string): void {
    const lease = this.leases.get(resourceId);
    if (!lease) throw new BusinessRuleError(`No lease for '${resourceId}'`);
    if (lease.ownerId !== ownerId) throw new BusinessRuleError(`Owner '${ownerId}' does not hold lease`);
    this.leases.delete(resourceId);
  }

  isLocked(resourceId: string): boolean {
    const lease = this.leases.get(resourceId);
    return !!lease && this.timeFn() <= lease.expiresAt;
  }
}
