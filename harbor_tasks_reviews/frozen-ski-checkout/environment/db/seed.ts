import { getDb } from './client.js';

export async function seed(): Promise<void> {
  const db = getDb();

  const existing = await db.event.count();
  if (existing > 0) return;

  const venue = await db.venue.create({
    data: {
      name: 'Grand Theater',
      street: '100 Main St', city: 'Springfield', state: 'IL', zip: '62701',
      maxOccupancy: 200,
      sections: JSON.stringify([
        { name: 'VIP', capacity: 20, seatIds: Array.from({length: 20}, (_, i) => `A${i+1}`) },
        { name: 'Premium', capacity: 60, seatIds: Array.from({length: 60}, (_, i) => `C${i+1}`) },
        { name: 'Regular', capacity: 120, seatIds: Array.from({length: 120}, (_, i) => `F${i+1}`) },
      ]),
    },
  });

  await db.event.create({
    data: {
      id: 'E1',
      venueId: venue.id,
      name: 'Opening Night',
      scheduledAt: new Date('2030-06-15T19:00:00Z'),
      vipPrice: 200, premiumPrice: 130, regularPrice: 70,
    },
  });

  await db.customer.createMany({
    data: [
      { id: 'C1', name: 'Alice', email: 'alice@example.com', age: 30, loyaltyTier: 'gold', isMember: true },
      { id: 'C2', name: 'Bob', email: 'bob@example.com', age: 25, loyaltyTier: 'standard', isMember: false },
      { id: 'C3', name: 'Carol', email: 'carol@example.com', age: 35, loyaltyTier: 'platinum', isMember: true },
      { id: 'C4', name: 'Dave', email: 'dave@example.com', age: 28, loyaltyTier: 'gold', isMember: true },
      { id: 'C5', name: 'Eve', email: 'eve@example.com', age: 40, loyaltyTier: 'silver', isMember: true },
      { id: 'C_SENIOR', name: 'Frank', email: 'frank@example.com', age: 65, loyaltyTier: 'standard', isMember: false },
      { id: 'C_SENIOR64', name: 'Grace', email: 'grace@example.com', age: 64, loyaltyTier: 'standard', isMember: false },
      { id: 'C_MEMBER_SENIOR', name: 'Henry', email: 'henry@example.com', age: 65, loyaltyTier: 'standard', isMember: true },
    ],
  });
}

seed().catch(console.error);
