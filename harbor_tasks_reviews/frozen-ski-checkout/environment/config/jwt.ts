export const jwtConfig = {
  secret: process.env['JWT_SECRET'] ?? 'dev-secret-change-in-production',
  expiresIn: '24h',
  refreshExpiresIn: '7d',
  issuer: 'booking-platform',
  audience: 'booking-api',
  algorithm: 'HS256' as const,
  clockToleranceSec: 30,
};
