export interface PromotionCode {
  code: string;
  discountAmount: number;
  discountType: 'flat' | 'percentage';
  expiresAt: Date;
  usageLimit: number;
  usageCount: number;
}
