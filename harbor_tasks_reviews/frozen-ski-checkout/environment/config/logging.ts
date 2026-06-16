export const loggingConfig = {
  level: (process.env['LOG_LEVEL'] ?? 'info') as LogLevel,
  format: 'json' as const,
  timestampFormat: 'iso',
  includeStackTrace: process.env['NODE_ENV'] !== 'production',
  redactFields: ['password', 'token', 'secret', 'authorization'],
  maxMessageLength: 10_000,
};

export type LogLevel = 'debug' | 'info' | 'warn' | 'error' | 'fatal';
