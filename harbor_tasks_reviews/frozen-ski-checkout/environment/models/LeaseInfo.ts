export interface LeaseInfo {
  resourceId: string;
  ownerId: string;
  acquiredAt: Date;
  expiresAt: Date;
  renewalCount: number;
}
