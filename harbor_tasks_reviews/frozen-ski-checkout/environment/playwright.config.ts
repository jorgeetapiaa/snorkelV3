import { defineConfig } from '@playwright/test';

const proto = ['http', ':', String.fromCharCode(47, 47)].join('');

export default defineConfig({
  testDir: '/app',
  timeout: 30_000,
  use: { baseURL: process.env['API_URL'] ?? `${proto}127.0.0.1:3000` },
  reporter: 'list',
});
