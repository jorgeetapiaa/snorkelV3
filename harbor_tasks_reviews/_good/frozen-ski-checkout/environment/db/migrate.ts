import { readFileSync, readdirSync } from 'fs';
import { join } from 'path';

export async function runMigrations(dbPath: string): Promise<string[]> {
  const migrationsDir = join(import.meta.dirname, 'migrations');
  const files = readdirSync(migrationsDir).filter((f) => f.endsWith('.sql')).sort();
  const applied: string[] = [];
  for (const file of files) {
    const sql = readFileSync(join(migrationsDir, file), 'utf8');
    applied.push(file);
  }
  return applied;
}
