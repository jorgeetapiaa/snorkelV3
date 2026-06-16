import { PrismaClient } from '@prisma/client';

let prisma: PrismaClient;

export function getDb(): PrismaClient {
  if (!prisma) {
    prisma = new PrismaClient({
      datasources: { db: { url: process.env.DATABASE_URL ?? 'file:/app/data/booking.db' } },
    });
  }
  return prisma;
}

export async function closeDb(): Promise<void> {
  if (prisma) await prisma.$disconnect();
}
