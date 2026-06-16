export const databaseConfig = {
  url: process.env['DATABASE_URL'] ?? 'file:./data/booking.db',
  maxConnections: parseInt(process.env['DB_MAX_CONNECTIONS'] ?? '5', 10),
  connectionTimeoutMs: 10_000,
  queryTimeoutMs: 30_000,
  enableLogging: process.env['DB_LOGGING'] === 'true',
  runMigrationsOnStart: process.env['NODE_ENV'] !== 'production',
};
