const request = require('supertest');
const mongoose = require('mongoose');
const { MongoMemoryServer } = require('mongodb-memory-server');
const app = require('../src/app');
const Apiary = require('../src/models/Apiary');
const Hive = require('../src/models/Hive');
const Inspection = require('../src/models/Inspection');
const ForageEvent = require('../src/models/ForageEvent');
const InterventionLog = require('../src/models/InterventionLog');
const { daysAgo } = require('../src/utils/dateUtils');

let mongo;

beforeAll(async () => {
  mongo = await MongoMemoryServer.create();
  await mongoose.connect(mongo.getUri());
});

afterAll(async () => {
  await mongoose.disconnect();
  await mongo.stop();
});

beforeEach(async () => {
  await Promise.all([
    Apiary.deleteMany({}),
    Hive.deleteMany({}),
    Inspection.deleteMany({}),
    ForageEvent.deleteMany({}),
    InterventionLog.deleteMany({})
  ]);
});

test('preview recommends pollination hold when pesticide event affects a pollination hive', async () => {
  const apiary = await Apiary.create({
    name: 'Test Orchard',
    region: 'North',
    floralZone: 'orchard-belt',
    pesticideAlertRadiusKm: 5,
    treatmentThresholds: { varroaMitesPer100Bees: 3, minimumFoodStoresKg: 5, minimumBroodFrames: 3 }
  });

  const hive = await Hive.create({ apiary: apiary._id, tag: 'TO-01', useForPollination: true, status: 'active' });

  await Inspection.create({
    hive: hive._id,
    inspectedAt: daysAgo(1),
    colonyStrength: 'strong',
    broodFrames: 6,
    broodPattern: 'solid',
    queenSeen: true,
    queenCells: 'none',
    foodStoresKg: 8,
    varroaMitesPer100Bees: 1.1,
    diseaseSigns: []
  });

  await ForageEvent.create({
    apiary: apiary._id,
    eventDate: daysAgo(1),
    eventType: 'pesticide-spray-nearby',
    severity: 'high',
    distanceKm: 2
  });

  const response = await request(app).get(`/api/recommendations/preview?apiaryId=${apiary._id}`).expect(200);
  expect(response.body.data).toHaveLength(1);
  expect(response.body.data[0].recommendedAction).toBe('hold-from-pollination');
  expect(response.body.data[0].priority).not.toBe('routine');
  expect(response.body.data[0].reasons.join(' ')).toMatch(/pesticide|pollination/i);
});

test('preview recommends mite treatment when mite count exceeds apiary threshold', async () => {
  const apiary = await Apiary.create({
    name: 'Mite Yard',
    region: 'Central',
    floralZone: 'mixed-crop',
    treatmentThresholds: { varroaMitesPer100Bees: 2.5, minimumFoodStoresKg: 4, minimumBroodFrames: 2 }
  });

  const hive = await Hive.create({ apiary: apiary._id, tag: 'MY-01', useForPollination: false, status: 'active' });

  await Inspection.create({
    hive: hive._id,
    inspectedAt: daysAgo(2),
    colonyStrength: 'medium',
    broodFrames: 4,
    broodPattern: 'solid',
    queenSeen: true,
    queenCells: 'none',
    foodStoresKg: 5,
    varroaMitesPer100Bees: 4.2,
    diseaseSigns: []
  });

  const response = await request(app).get('/api/recommendations/preview').expect(200);
  expect(response.body.data[0].recommendedAction).toBe('mite-treatment-needed');
  expect(response.body.data[0].riskScore).toBeGreaterThanOrEqual(30);
  expect(response.body.data[0].reasons.join(' ')).toMatch(/Varroa/);
});

test('preview escalates queen concern when unresolved queen log exists', async () => {
  const apiary = await Apiary.create({
    name: 'Queen Risk Yard',
    region: 'South',
    floralZone: 'forest-edge',
    treatmentThresholds: { varroaMitesPer100Bees: 3, minimumFoodStoresKg: 5, minimumBroodFrames: 3 }
  });

  const hive = await Hive.create({ apiary: apiary._id, tag: 'QR-01', status: 'active' });

  await Inspection.create({
    hive: hive._id,
    inspectedAt: daysAgo(1),
    colonyStrength: 'medium',
    broodFrames: 3,
    broodPattern: 'spotty',
    queenSeen: false,
    queenCells: 'supersedure',
    foodStoresKg: 6,
    varroaMitesPer100Bees: 1.5,
    diseaseSigns: []
  });

  await InterventionLog.create({
    hive: hive._id,
    performedAt: daysAgo(8),
    interventionType: 'queen-check',
    outcome: 'unresolved',
    notes: 'Still uncertain after last inspection.'
  });

  const response = await request(app).get('/api/recommendations/preview').expect(200);
  expect(response.body.data[0].recommendedAction).toBe('queen-check-needed');
  expect(response.body.data[0].reasons.join(' ')).toMatch(/unresolved|queen/i);
  expect(response.body.data[0].riskScore).toBeGreaterThan(40);
});
