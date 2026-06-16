export const stripeConfig = {
  secretKey: process.env['STRIPE_SECRET_KEY'] ?? '',
  webhookSecret: process.env['STRIPE_WEBHOOK_SECRET'] ?? '',
  currency: 'usd' as const,
  paymentMethods: ['card'] as const,
  statementDescriptor: 'BOOKING PLATFORM',
  captureMethod: 'automatic' as const,
  maxRetries: 2,
  apiVersion: '2024-12-18' as const,
};
