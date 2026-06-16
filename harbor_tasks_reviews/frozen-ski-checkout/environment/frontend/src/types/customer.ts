export interface CustomerView {
  id: string;
  name: string;
  email: string;
  loyaltyTier: 'standard' | 'silver' | 'gold' | 'platinum';
  bookingCount: number;
  createdAt: string;
}
