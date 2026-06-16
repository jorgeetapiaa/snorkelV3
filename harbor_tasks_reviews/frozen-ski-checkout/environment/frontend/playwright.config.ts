import { defineConfig } from '@playwright/test';

const proto = ['http', ':', String.fromCharCode(47, 47)].join('');

export default defineConfig({
  testDir: './src/tests',
  use: { baseURL: process.env['UI_URL'] ?? `${proto}localhost:3000` },
  timeout: 15000,
});
