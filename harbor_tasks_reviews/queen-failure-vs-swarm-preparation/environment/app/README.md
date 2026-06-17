# apiary-colony-intervention-router

A production-like Express.js and MongoDB application for small and mid-sized apiary operators. The app records apiaries, hives, inspections, and forage or pesticide events, then evaluates colony conditions to recommend practical interventions.

Unlike a basic CRUD demo, the app includes a decision workflow: `GET /api/recommendations/preview` reads MongoDB data across apiaries, hives, recent inspections, and recent forage events to calculate a colony risk score and recommend actions such as `routine-monitor`, `feed-and-monitor`, `mite-treatment-needed`, `queen-check-needed`, `hold-from-pollination`, or `urgent-inspection`.

## Why this app exists

Apiary operators often make intervention decisions from scattered notes: mite counts, queen status, brood pattern, forage availability, pesticide alerts, and whether a hive is scheduled for pollination work. This app centralizes those signals and produces explainable recommendations with reasons.

## Tech stack

- Node.js
- Express.js
- MongoDB
- Mongoose
- Joi validation
- Jest + Supertest + mongodb-memory-server for behavioral tests

## Setup

```bash
npm install
cp .env.example .env
npm run seed
npm run dev
```

The default API base URL is:

```text
http://localhost:5000
```

## Environment variables

| Variable | Description | Example |
|---|---|---|
| `NODE_ENV` | Runtime environment | `development` |
| `PORT` | HTTP port | `5000` |
| `MONGO_URI` | MongoDB connection string | `mongodb://127.0.0.1:27017/apiary_colony_intervention_router` |
| `LOG_LEVEL` | Morgan log level | `dev` |

## Seed data

Run:

```bash
npm run seed
```

The seed script creates sample apiaries, hives, inspections, forage events, and intervention logs. The sample data is intentionally varied so the preview endpoint returns different recommendations.

## Useful endpoints

### Health

```bash
curl http://localhost:5000/health
```

### Create an apiary

```bash
curl -X POST http://localhost:5000/api/apiaries \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Canal Edge Apiary",
    "region": "Haryana",
    "floralZone": "mustard-belt",
    "pesticideAlertRadiusKm": 4,
    "treatmentThresholds": {
      "varroaMitesPer100Bees": 3,
      "minimumFoodStoresKg": 5
    }
  }'
```

### Create a hive

```bash
curl -X POST http://localhost:5000/api/hives \
  -H "Content-Type: application/json" \
  -d '{
    "apiary": "REPLACE_WITH_APIARY_ID",
    "tag": "CE-01",
    "hiveType": "langstroth",
    "queenYear": 2025,
    "useForPollination": true,
    "status": "active"
  }'
```

### Record an inspection

```bash
curl -X POST http://localhost:5000/api/inspections \
  -H "Content-Type: application/json" \
  -d '{
    "hive": "REPLACE_WITH_HIVE_ID",
    "inspectedAt": "2026-05-25T09:00:00.000Z",
    "colonyStrength": "medium",
    "broodFrames": 4,
    "broodPattern": "spotty",
    "queenSeen": false,
    "queenCells": "supersedure",
    "foodStoresKg": 3.2,
    "varroaMitesPer100Bees": 4.4,
    "smallHiveBeetleCount": 8,
    "diseaseSigns": [],
    "temperament": "defensive",
    "notes": "Uneven brood pattern and reduced stores."
  }'
```

### Record a forage or pesticide event

```bash
curl -X POST http://localhost:5000/api/forage-events \
  -H "Content-Type: application/json" \
  -d '{
    "apiary": "REPLACE_WITH_APIARY_ID",
    "eventDate": "2026-05-29T07:00:00.000Z",
    "eventType": "pesticide-spray-nearby",
    "severity": "high",
    "distanceKm": 2.5,
    "notes": "Neighboring orchard spray reported."
  }'
```

### Preview intervention recommendations

```bash
curl "http://localhost:5000/api/recommendations/preview"
```

Filter to one apiary:

```bash
curl "http://localhost:5000/api/recommendations/preview?apiaryId=REPLACE_WITH_APIARY_ID"
```

Example response shape:

```json
{
  "data": [
    {
      "hive": { "tag": "RR-02" },
      "apiary": { "name": "Riverbend Apiary" },
      "latestInspection": { "colonyStrength": "weak" },
      "riskScore": 82,
      "priority": "emergency",
      "recommendedAction": "hold-from-pollination",
      "reasons": [
        "Recent high-severity pesticide event within apiary alert radius.",
        "Hive is currently eligible for pollination work, so pesticide pressure requires a pollination hold."
      ],
      "suggestedInterventions": [
        "Move hive out of pollination queue until field exposure risk clears.",
        "Inspect entrance activity and adult bee mortality within 24 hours."
      ]
    }
  ]
}
```

## Decision logic summary

The recommendation service considers:

- Latest inspection per hive
- Varroa count against apiary-specific threshold
- Queen visibility, queen cells, brood pattern, and brood frames
- Food stores compared with minimum stores
- Disease signs and pest pressure
- Recent dearth, nectar-flow, rain-lock-in, and pesticide events
- Whether the hive is active and used for pollination

The service returns explainable reasons and intervention suggestions with each recommendation.

## Run tests

```bash
npm test
```

The tests use an in-memory MongoDB instance and validate the observable behavior of the recommendation workflow.

## Project structure

```text
src/
  app.js
  server.js
  config/
  controllers/
  middleware/
  models/
  routes/
  services/
  utils/
  validators/
scripts/
  seed.js
tests/
  recommendation.preview.test.js
docs/
```
