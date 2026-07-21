# Command the sky fleet

Play the constellation campaign game under /app by adding /app/constellation-player.mjs. This ESM module is your fleet and must export playTurn. The replay field freezes one observation each epoch and expects a full fleet assignment back. The same export must handle unseen campaigns with different fleets, station graphs, eclipse stretches, thermal pressure, and score floors.

Each turn returns one object with an assignments array covering every satellite exactly once. Modes are idle, charge, radiate, image, and downlink. Image needs a target field. Downlink needs a station field. Example shape:

```json
{
  "assignments": [
    {"sat": "alpha", "mode": "image", "target": "reef-a"},
    {"sat": "beta", "mode": "downlink", "station": "kiruna"}
  ]
}
```

A campaign is won only when its replay ends fleet_victorious. Capture and downlink every mandatory target before its deadline, stay inside battery, heat, and storage caps, and clear minimum_score. The rules and scoring live in /app/field-guide/constellation-handbook.md. Campaign and turn shapes are under /app/schemas. Practice campaigns are under /app/campaigns. Check your fleet with node /app/tools/replay-constellation.mjs /app/constellation-player.mjs /app/campaigns/coastal-dawn.json. Treat the supplied constellation engine, replay tools, field guide, schemas, campaigns, and /app/package.json as the game board and leave them as found.
