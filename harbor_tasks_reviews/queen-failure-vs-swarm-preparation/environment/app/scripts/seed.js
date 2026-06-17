const mongoose = require('mongoose');
const { connectDB, disconnectDB } = require('../src/config/db');
const Apiary = require('../src/models/Apiary');
const Hive = require('../src/models/Hive');
const Inspection = require('../src/models/Inspection');
const ForageEvent = require('../src/models/ForageEvent');
const InterventionLog = require('../src/models/InterventionLog');
const { daysAgo } = require('../src/utils/dateUtils');

async function seed() {
  await connectDB();

  await Promise.all([
    Apiary.deleteMany({}),
    Hive.deleteMany({}),
    Inspection.deleteMany({}),
    ForageEvent.deleteMany({}),
    InterventionLog.deleteMany({})
  ]);

  const [riverbend, orchardGate, rooftop] = await Apiary.create([
    {
      name: 'Riverbend Apiary',
      region: 'Haryana',
      floralZone: 'mustard-belt',
      pesticideAlertRadiusKm: 4,
      treatmentThresholds: {
        varroaMitesPer100Bees: 3,
        minimumFoodStoresKg: 5,
        minimumBroodFrames: 3,
        beetleWatchCount: 18
      }
    },
    {
      name: 'Orchard Gate Apiary',
      region: 'Himachal foothills',
      floralZone: 'orchard-belt',
      pesticideAlertRadiusKm: 5,
      treatmentThresholds: {
        varroaMitesPer100Bees: 2.5,
        minimumFoodStoresKg: 6,
        minimumBroodFrames: 4,
        beetleWatchCount: 20
      }
    },
    {
      name: 'Rooftop Pollinator Yard',
      region: 'Delhi NCR',
      floralZone: 'urban-garden',
      pesticideAlertRadiusKm: 2,
      treatmentThresholds: {
        varroaMitesPer100Bees: 3.5,
        minimumFoodStoresKg: 4,
        minimumBroodFrames: 2,
        beetleWatchCount: 15
      }
    }
  ]);

  const [rr01, rr02, og01, og02, rt01] = await Hive.create([
    { apiary: riverbend._id, tag: 'RR-01', hiveType: 'langstroth', queenYear: 2025, useForPollination: true, status: 'active' },
    { apiary: riverbend._id, tag: 'RR-02', hiveType: 'langstroth', queenYear: 2024, useForPollination: true, status: 'active' },
    { apiary: orchardGate._id, tag: 'OG-01', hiveType: 'langstroth', queenYear: 2023, useForPollination: true, status: 'active' },
    { apiary: orchardGate._id, tag: 'OG-02', hiveType: 'nucleus-box', queenYear: 2026, useForPollination: false, status: 'active' },
    { apiary: rooftop._id, tag: 'RT-01', hiveType: 'top-bar', queenYear: 2025, useForPollination: false, status: 'active' }
  ]);

  await Inspection.create([
    {
      hive: rr01._id,
      inspectedAt: daysAgo(2),
      colonyStrength: 'strong',
      broodFrames: 6,
      broodPattern: 'solid',
      queenSeen: true,
      queenCells: 'none',
      foodStoresKg: 7.5,
      varroaMitesPer100Bees: 1.2,
      smallHiveBeetleCount: 3,
      diseaseSigns: [],
      temperament: 'calm',
      notes: 'Healthy build-up and clean brood nest.'
    },
    {
      hive: rr02._id,
      inspectedAt: daysAgo(1),
      colonyStrength: 'medium',
      broodFrames: 4,
      broodPattern: 'patchy',
      queenSeen: true,
      queenCells: 'none',
      foodStoresKg: 6,
      varroaMitesPer100Bees: 2.1,
      smallHiveBeetleCount: 6,
      diseaseSigns: [],
      temperament: 'watchful',
      notes: 'Acceptable inspection but field exposure risk exists.'
    },
    {
      hive: og01._id,
      inspectedAt: daysAgo(3),
      colonyStrength: 'weak',
      broodFrames: 2,
      broodPattern: 'spotty',
      queenSeen: false,
      queenCells: 'supersedure',
      foodStoresKg: 4.2,
      varroaMitesPer100Bees: 4.8,
      smallHiveBeetleCount: 12,
      diseaseSigns: ['deformed-wing-virus'],
      temperament: 'defensive',
      notes: 'Wing deformity on multiple bees and queen uncertainty.'
    },
    {
      hive: og02._id,
      inspectedAt: daysAgo(4),
      colonyStrength: 'weak',
      broodFrames: 2,
      broodPattern: 'patchy',
      queenSeen: true,
      queenCells: 'none',
      foodStoresKg: 2.4,
      varroaMitesPer100Bees: 1.9,
      smallHiveBeetleCount: 7,
      diseaseSigns: [],
      temperament: 'calm',
      notes: 'Nucleus colony needs feeding support.'
    },
    {
      hive: rt01._id,
      inspectedAt: daysAgo(2),
      colonyStrength: 'medium',
      broodFrames: 3,
      broodPattern: 'solid',
      queenSeen: true,
      queenCells: 'none',
      foodStoresKg: 4.5,
      varroaMitesPer100Bees: 4.1,
      smallHiveBeetleCount: 4,
      diseaseSigns: [],
      temperament: 'calm',
      notes: 'Mite count above urban-yard threshold.'
    }
  ]);

  await ForageEvent.create([
    {
      apiary: riverbend._id,
      eventDate: daysAgo(2),
      eventType: 'pesticide-spray-nearby',
      severity: 'high',
      distanceKm: 2.8,
      notes: 'Nearby vegetable field spray reported by farmer.'
    },
    {
      apiary: orchardGate._id,
      eventDate: daysAgo(5),
      eventType: 'dearth',
      severity: 'medium',
      distanceKm: 1.5,
      notes: 'Low floral availability before next orchard bloom.'
    },
    {
      apiary: rooftop._id,
      eventDate: daysAgo(1),
      eventType: 'nectar-flow',
      severity: 'low',
      distanceKm: 0.5,
      notes: 'Urban flowering trees in bloom.'
    }
  ]);

  await InterventionLog.create([
    {
      hive: og01._id,
      performedAt: daysAgo(12),
      interventionType: 'queen-check',
      outcome: 'unresolved',
      notes: 'No eggs found; asked to recheck after one cycle.'
    },
    {
      hive: rt01._id,
      performedAt: daysAgo(20),
      interventionType: 'mite-treatment',
      outcome: 'monitoring',
      notes: 'Previous treatment applied; retest pending.'
    }
  ]);

  console.log('Seeded apiary-colony-intervention-router data');
  await disconnectDB();
}

seed().catch(async (error) => {
  console.error(error);
  await mongoose.connection.close();
  process.exit(1);
});
