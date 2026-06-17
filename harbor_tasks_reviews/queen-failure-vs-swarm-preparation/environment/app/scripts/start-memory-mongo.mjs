import { MongoMemoryServer } from 'mongodb-memory-server';

const port = Number(process.env.MONGODB_PORT || 27017);
const dbPath = process.env.MONGO_DATA_DIR || '/data/db';

const mongo = await MongoMemoryServer.create({
  instance: {
    port,
    dbPath,
    storageEngine: 'wiredTiger',
    ip: '127.0.0.1'
  }
});

console.log(`MongoDB memory server listening at ${mongo.getUri()}`);

async function shutdown() {
  await mongo.stop();
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

setInterval(() => {}, 60_000);
