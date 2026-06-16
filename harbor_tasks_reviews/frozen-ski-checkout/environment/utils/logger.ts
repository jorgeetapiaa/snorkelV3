import { loggingConfig, type LogLevel } from '../config/logging.js';

const LEVELS: Record<LogLevel, number> = { debug: 0, info: 1, warn: 2, error: 3, fatal: 4 };

function shouldLog(level: LogLevel): boolean {
  return LEVELS[level] >= LEVELS[loggingConfig.level];
}

function formatEntry(level: LogLevel, message: string, meta?: Record<string, unknown>): string {
  const entry = { timestamp: new Date().toISOString(), level, message, ...meta };
  return JSON.stringify(entry);
}

export const logger = {
  debug: (msg: string, meta?: Record<string, unknown>) => shouldLog('debug') && console.debug(formatEntry('debug', msg, meta)),
  info: (msg: string, meta?: Record<string, unknown>) => shouldLog('info') && console.info(formatEntry('info', msg, meta)),
  warn: (msg: string, meta?: Record<string, unknown>) => shouldLog('warn') && console.warn(formatEntry('warn', msg, meta)),
  error: (msg: string, meta?: Record<string, unknown>) => shouldLog('error') && console.error(formatEntry('error', msg, meta)),
};
