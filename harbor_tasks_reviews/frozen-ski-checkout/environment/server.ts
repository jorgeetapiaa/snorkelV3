import { createApp } from './app.js';
import { seed } from './db/seed.js';

const PORT = process.env.PORT ?? 3000;

async function main() {
  await seed();
  const app = createApp();
  app.listen(PORT, () => console.log(`Booking platform running on :${PORT}`));
}

main().catch(console.error);
