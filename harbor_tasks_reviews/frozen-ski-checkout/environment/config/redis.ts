export const redisConfig = {
  enabled: Boolean(process.env['REDIS_URL']),
  url: process.env['REDIS_URL'] ?? '',
  maxRetriesPerRequest: 3,
  connectTimeoutMs: 5_000,
  commandTimeoutMs: 2_000,
  keyPrefix: 'bp:',
  db: parseInt(process.env['REDIS_DB'] ?? '0', 10),
  lazyConnect: true,
};
