export const appConfig = {
  port: parseInt(process.env['PORT'] ?? '3000', 10),
  host: process.env['HOST'] ?? '0.0.0.0',
  env: process.env['NODE_ENV'] ?? 'development',
  apiPrefix: '/api',
  corsOrigins: (process.env['CORS_ORIGINS'] ?? '').split(',').filter(Boolean),
  shutdownTimeoutMs: 10_000,
};
