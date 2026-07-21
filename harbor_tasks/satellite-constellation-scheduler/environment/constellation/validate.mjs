function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function requireKeys(value, keys, label) {
  if (!isObject(value)) throw new Error(`${label} must be an object`);
  const have = Object.keys(value).sort();
  const want = [...keys].sort();
  if (JSON.stringify(have) !== JSON.stringify(want)) {
    throw new Error(`${label} keys must be exactly ${want.join(", ")}`);
  }
  return value;
}

function requireInt(value, label, minimum = 0) {
  if (!Number.isInteger(value) || value < minimum) {
    throw new Error(`${label} must be an integer >= ${minimum}`);
  }
  return value;
}

function requireString(value, label) {
  if (typeof value !== "string" || value.length === 0) {
    throw new Error(`${label} must be a nonempty string`);
  }
  return value;
}

export function validateMission(raw) {
  const mission = requireKeys(
    raw,
    [
      "mission_id",
      "epochs",
      "minimum_score",
      "battery_cap",
      "heat_cap",
      "storage_cap",
      "charge_rate",
      "idle_drain",
      "radiate_cool",
      "radiate_cost",
      "image_cost",
      "image_heat",
      "downlink_cost",
      "downlink_heat",
      "satellites",
      "stations",
      "targets",
      "timeline",
    ],
    "mission",
  );
  requireString(mission.mission_id, "mission_id");
  requireInt(mission.epochs, "epochs", 1);
  requireInt(mission.minimum_score, "minimum_score", 0);
  requireInt(mission.battery_cap, "battery_cap", 1);
  requireInt(mission.heat_cap, "heat_cap", 1);
  requireInt(mission.storage_cap, "storage_cap", 1);
  requireInt(mission.charge_rate, "charge_rate", 1);
  requireInt(mission.idle_drain, "idle_drain", 0);
  requireInt(mission.radiate_cool, "radiate_cool", 1);
  requireInt(mission.radiate_cost, "radiate_cost", 0);
  requireInt(mission.image_cost, "image_cost", 1);
  requireInt(mission.image_heat, "image_heat", 0);
  requireInt(mission.downlink_cost, "downlink_cost", 1);
  requireInt(mission.downlink_heat, "downlink_heat", 0);

  if (!Array.isArray(mission.satellites) || mission.satellites.length === 0) {
    throw new Error("satellites must be a nonempty array");
  }
  const satIds = new Set();
  for (const [index, rawSat] of mission.satellites.entries()) {
    const sat = requireKeys(
      rawSat,
      ["id", "battery", "heat", "storage"],
      `satellites[${index}]`,
    );
    requireString(sat.id, `satellites[${index}].id`);
    if (satIds.has(sat.id)) throw new Error(`duplicate satellite ${sat.id}`);
    satIds.add(sat.id);
    requireInt(sat.battery, `${sat.id}.battery`, 0);
    requireInt(sat.heat, `${sat.id}.heat`, 0);
    requireInt(sat.storage, `${sat.id}.storage`, 0);
    if (sat.battery > mission.battery_cap) throw new Error(`${sat.id} battery exceeds cap`);
    if (sat.heat > mission.heat_cap) throw new Error(`${sat.id} heat exceeds cap`);
    if (sat.storage > mission.storage_cap) throw new Error(`${sat.id} storage exceeds cap`);
    if (sat.storage !== 0) throw new Error(`${sat.id} must start with empty storage`);
  }

  if (!Array.isArray(mission.stations) || mission.stations.length === 0) {
    throw new Error("stations must be a nonempty array");
  }
  const stationIds = new Set();
  for (const [index, rawStation] of mission.stations.entries()) {
    const station = requireKeys(
      rawStation,
      ["id", "bandwidth"],
      `stations[${index}]`,
    );
    requireString(station.id, `stations[${index}].id`);
    if (stationIds.has(station.id)) throw new Error(`duplicate station ${station.id}`);
    stationIds.add(station.id);
    requireInt(station.bandwidth, `${station.id}.bandwidth`, 1);
  }

  if (!Array.isArray(mission.targets) || mission.targets.length === 0) {
    throw new Error("targets must be a nonempty array");
  }
  const targetIds = new Set();
  let mandatoryCount = 0;
  for (const [index, rawTarget] of mission.targets.entries()) {
    const target = requireKeys(
      rawTarget,
      ["id", "priority", "data_size", "deadline", "mandatory"],
      `targets[${index}]`,
    );
    requireString(target.id, `targets[${index}].id`);
    if (targetIds.has(target.id)) throw new Error(`duplicate target ${target.id}`);
    targetIds.add(target.id);
    requireInt(target.priority, `${target.id}.priority`, 1);
    requireInt(target.data_size, `${target.id}.data_size`, 1);
    requireInt(target.deadline, `${target.id}.deadline`, 0);
    if (target.deadline >= mission.epochs) {
      throw new Error(`${target.id}.deadline must be an epoch index below epochs`);
    }
    if (typeof target.mandatory !== "boolean") {
      throw new Error(`${target.id}.mandatory must be a boolean`);
    }
    if (target.mandatory) mandatoryCount += 1;
  }
  if (mandatoryCount === 0) throw new Error("at least one target must be mandatory");

  if (!Array.isArray(mission.timeline) || mission.timeline.length !== mission.epochs) {
    throw new Error("timeline must contain exactly epochs entries");
  }
  for (const [epoch, rawSlot] of mission.timeline.entries()) {
    const slot = requireKeys(
      rawSlot,
      ["eclipse", "visibility", "contacts", "outages"],
      `timeline[${epoch}]`,
    );
    if (
      !Array.isArray(slot.eclipse) ||
      new Set(slot.eclipse).size !== slot.eclipse.length ||
      !slot.eclipse.every((id) => satIds.has(id))
    ) {
      throw new Error(`timeline[${epoch}].eclipse is invalid`);
    }
    if (!Array.isArray(slot.visibility)) {
      throw new Error(`timeline[${epoch}].visibility must be an array`);
    }
    const visKeys = new Set();
    for (const [index, rawVis] of slot.visibility.entries()) {
      const vis = requireKeys(
        rawVis,
        ["sat", "target", "quality"],
        `timeline[${epoch}].visibility[${index}]`,
      );
      if (!satIds.has(vis.sat) || !targetIds.has(vis.target)) {
        throw new Error(`timeline[${epoch}].visibility[${index}] references unknown ids`);
      }
      requireInt(vis.quality, `timeline[${epoch}].visibility[${index}].quality`, 1);
      if (vis.quality > 5) {
        throw new Error(`timeline[${epoch}].visibility[${index}].quality must be <= 5`);
      }
      const key = `${vis.sat}\0${vis.target}`;
      if (visKeys.has(key)) {
        throw new Error(`timeline[${epoch}].visibility duplicates ${vis.sat}/${vis.target}`);
      }
      visKeys.add(key);
    }
    if (!Array.isArray(slot.contacts)) {
      throw new Error(`timeline[${epoch}].contacts must be an array`);
    }
    const contactKeys = new Set();
    for (const [index, rawContact] of slot.contacts.entries()) {
      const contact = requireKeys(
        rawContact,
        ["sat", "station"],
        `timeline[${epoch}].contacts[${index}]`,
      );
      if (!satIds.has(contact.sat) || !stationIds.has(contact.station)) {
        throw new Error(`timeline[${epoch}].contacts[${index}] references unknown ids`);
      }
      const key = `${contact.sat}\0${contact.station}`;
      if (contactKeys.has(key)) {
        throw new Error(`timeline[${epoch}].contacts duplicates ${contact.sat}/${contact.station}`);
      }
      contactKeys.add(key);
    }
    if (
      !Array.isArray(slot.outages) ||
      new Set(slot.outages).size !== slot.outages.length ||
      !slot.outages.every((id) => stationIds.has(id))
    ) {
      throw new Error(`timeline[${epoch}].outages is invalid`);
    }
  }

  return structuredClone(mission);
}

export function validateAssignments(raw, satIds) {
  const body = requireKeys(raw, ["assignments"], "turn");
  if (!Array.isArray(body.assignments) || body.assignments.length !== satIds.size) {
    throw new Error("assignments must cover every satellite once");
  }
  const seen = new Set();
  const normalized = [];
  for (const [index, rawAssign] of body.assignments.entries()) {
    if (!isObject(rawAssign) || typeof rawAssign.mode !== "string") {
      throw new Error(`assignments[${index}] must include a mode`);
    }
    const mode = rawAssign.mode;
    requireString(rawAssign.sat, `assignments[${index}].sat`);
    if (!satIds.has(rawAssign.sat)) {
      throw new Error(`assignments[${index}] references unknown satellite`);
    }
    if (seen.has(rawAssign.sat)) {
      throw new Error(`satellite ${rawAssign.sat} assigned more than once`);
    }
    seen.add(rawAssign.sat);

    if (mode === "idle" || mode === "charge" || mode === "radiate") {
      const assign = requireKeys(rawAssign, ["sat", "mode"], `assignments[${index}]`);
      normalized.push({ sat: assign.sat, mode: assign.mode });
      continue;
    }
    if (mode === "image") {
      const assign = requireKeys(
        rawAssign,
        ["sat", "mode", "target"],
        `assignments[${index}]`,
      );
      requireString(assign.target, `assignments[${index}].target`);
      normalized.push({ sat: assign.sat, mode: "image", target: assign.target });
      continue;
    }
    if (mode === "downlink") {
      const assign = requireKeys(
        rawAssign,
        ["sat", "mode", "station"],
        `assignments[${index}]`,
      );
      requireString(assign.station, `assignments[${index}].station`);
      normalized.push({ sat: assign.sat, mode: "downlink", station: assign.station });
      continue;
    }
    throw new Error(`assignments[${index}] has unknown mode`);
  }
  if (seen.size !== satIds.size) {
    throw new Error("assignments must include every satellite");
  }
  return normalized;
}
