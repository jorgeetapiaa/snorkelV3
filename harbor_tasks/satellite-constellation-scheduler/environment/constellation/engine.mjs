import { validateAssignments, validateMission } from "./validate.mjs";

function clonePackets(packets) {
  return packets.map((packet) => ({ ...packet }));
}

function sortPackets(packets) {
  return [...packets].sort((left, right) => {
    if (left.deadline !== right.deadline) return left.deadline - right.deadline;
    if (right.priority !== left.priority) return right.priority - left.priority;
    return left.target.localeCompare(right.target);
  });
}

function finalizeScore(state) {
  const batteryBonus = Math.floor(
    [...state.satellites.values()].reduce((sum, sat) => sum + sat.battery, 0) / 4,
  );
  state.score = state.link_score + batteryBonus;
}

export function createMission(rawMission) {
  const mission = validateMission(rawMission);
  const satellites = new Map();
  for (const sat of mission.satellites) {
    satellites.set(sat.id, {
      id: sat.id,
      battery: sat.battery,
      heat: sat.heat,
      storage: sat.storage,
      packets: [],
      online: true,
    });
  }
  const targets = new Map();
  for (const target of mission.targets) {
    targets.set(target.id, {
      ...target,
      status: "open",
      quality: null,
      holder: null,
    });
  }
  return {
    mission,
    epoch: 0,
    satellites,
    targets,
    link_score: 0,
    score: 0,
    status: "active",
    end_reason: null,
    mandatory_downlinked: 0,
    mandatory_total: [...targets.values()].filter((target) => target.mandatory).length,
  };
}

export function observeMission(state) {
  const slot = state.mission.timeline[state.epoch] || {
    eclipse: [],
    visibility: [],
    contacts: [],
    outages: [],
  };
  return {
    mission_id: state.mission.mission_id,
    epoch: state.epoch,
    epochs: state.mission.epochs,
    minimum_score: state.mission.minimum_score,
    caps: {
      battery: state.mission.battery_cap,
      heat: state.mission.heat_cap,
      storage: state.mission.storage_cap,
    },
    rates: {
      charge: state.mission.charge_rate,
      idle_drain: state.mission.idle_drain,
      radiate_cool: state.mission.radiate_cool,
      radiate_cost: state.mission.radiate_cost,
      image_cost: state.mission.image_cost,
      image_heat: state.mission.image_heat,
      downlink_cost: state.mission.downlink_cost,
      downlink_heat: state.mission.downlink_heat,
    },
    satellites: [...state.satellites.values()].map((sat) => ({
      id: sat.id,
      battery: sat.battery,
      heat: sat.heat,
      storage: sat.storage,
      online: sat.online,
      packets: clonePackets(sat.packets),
    })),
    stations: state.mission.stations.map((station) => ({ ...station })),
    targets: [...state.targets.values()].map((target) => ({
      id: target.id,
      priority: target.priority,
      data_size: target.data_size,
      deadline: target.deadline,
      mandatory: target.mandatory,
      status: target.status,
      quality: target.quality,
      holder: target.holder,
    })),
    now: {
      eclipse: [...slot.eclipse],
      visibility: slot.visibility.map((entry) => ({ ...entry })),
      contacts: slot.contacts.map((entry) => ({ ...entry })),
      outages: [...slot.outages],
    },
    timeline: state.mission.timeline.map((entry) => ({
      eclipse: [...entry.eclipse],
      visibility: entry.visibility.map((row) => ({ ...row })),
      contacts: entry.contacts.map((row) => ({ ...row })),
      outages: [...entry.outages],
    })),
    score: state.score,
    link_score: state.link_score,
    status: state.status,
    end_reason: state.end_reason,
    mandatory_downlinked: state.mandatory_downlinked,
    mandatory_total: state.mandatory_total,
  };
}

function fail(state, reason) {
  state.status = "failed";
  state.end_reason = reason;
  finalizeScore(state);
}

function applyIdle(mission, sat, eclipsed) {
  if (eclipsed) {
    sat.battery = Math.max(0, sat.battery - mission.idle_drain);
  } else {
    sat.battery = Math.min(mission.battery_cap, sat.battery + Math.floor(mission.charge_rate / 2));
  }
  sat.heat = Math.max(0, sat.heat - 1);
}

function applyCharge(mission, sat, eclipsed) {
  if (!eclipsed) {
    sat.battery = Math.min(mission.battery_cap, sat.battery + mission.charge_rate);
  }
  sat.heat = Math.max(0, sat.heat - 1);
}

function applyRadiate(mission, sat) {
  if (sat.battery < mission.radiate_cost) {
    throw new Error(`${sat.id} lacks power to radiate`);
  }
  sat.battery -= mission.radiate_cost;
  sat.heat = Math.max(0, sat.heat - mission.radiate_cool);
}

function applyImage(state, sat, targetId, quality) {
  const mission = state.mission;
  const target = state.targets.get(targetId);
  if (!target || target.status !== "open") {
    throw new Error(`${sat.id} cannot image ${targetId}`);
  }
  if (quality === undefined) {
    throw new Error(`${sat.id} has no visibility on ${targetId}`);
  }
  if (sat.battery < mission.image_cost) {
    throw new Error(`${sat.id} lacks power to image`);
  }
  if (sat.storage + target.data_size > mission.storage_cap) {
    throw new Error(`${sat.id} lacks storage for ${targetId}`);
  }
  if (sat.heat + mission.image_heat > mission.heat_cap) {
    throw new Error(`${sat.id} would overheat imaging ${targetId}`);
  }
  sat.battery -= mission.image_cost;
  sat.heat += mission.image_heat;
  sat.storage += target.data_size;
  sat.packets.push({
    target: target.id,
    priority: target.priority,
    data_size: target.data_size,
    deadline: target.deadline,
    quality,
    mandatory: target.mandatory,
  });
  target.status = "captured";
  target.quality = quality;
  target.holder = sat.id;
}

function applyDownlink(state, sat, stationId, bandwidthLeft, stationClaimed) {
  const mission = state.mission;
  if (stationClaimed.has(stationId)) {
    throw new Error(`station ${stationId} already claimed this epoch`);
  }
  if (sat.battery < mission.downlink_cost) {
    throw new Error(`${sat.id} lacks power to downlink`);
  }
  if (sat.heat + mission.downlink_heat > mission.heat_cap) {
    throw new Error(`${sat.id} would overheat during downlink`);
  }
  if (sat.packets.length === 0) {
    throw new Error(`${sat.id} has no packets to downlink`);
  }
  const station = mission.stations.find((entry) => entry.id === stationId);
  if (!station) throw new Error(`unknown station ${stationId}`);
  let budget = bandwidthLeft.get(stationId);
  if (budget === undefined) throw new Error(`station ${stationId} has no bandwidth budget`);

  const ordered = sortPackets(sat.packets);
  const kept = [];
  let sentScore = 0;
  let sentSize = 0;
  for (const packet of ordered) {
    if (packet.data_size <= budget) {
      budget -= packet.data_size;
      sentSize += packet.data_size;
      sentScore += packet.priority * packet.quality;
      const target = state.targets.get(packet.target);
      if (target && target.status === "captured") {
        target.status = "downlinked";
        if (target.mandatory) state.mandatory_downlinked += 1;
      }
    } else {
      kept.push(packet);
    }
  }
  if (sentSize === 0) {
    throw new Error(`${sat.id} could not fit any packet into ${stationId}`);
  }
  sat.packets = kept;
  sat.storage -= sentSize;
  sat.battery -= mission.downlink_cost;
  sat.heat += mission.downlink_heat;
  state.link_score += sentScore;
  stationClaimed.add(stationId);
  bandwidthLeft.set(stationId, budget);
}

export function applyTurn(state, rawTurn) {
  if (state.status !== "active") throw new Error("mission is already complete");
  const mission = state.mission;
  const satIds = new Set(state.satellites.keys());
  const assignments = validateAssignments(rawTurn, satIds);
  const slot = mission.timeline[state.epoch];
  const eclipsed = new Set(slot.eclipse);
  const outages = new Set(slot.outages);
  const visibility = new Map(
    slot.visibility.map((entry) => [`${entry.sat}\0${entry.target}`, entry.quality]),
  );
  const contacts = new Set(slot.contacts.map((entry) => `${entry.sat}\0${entry.station}`));
  const imagedTargets = new Set();
  const stationClaimed = new Set();
  const bandwidthLeft = new Map(mission.stations.map((station) => [station.id, station.bandwidth]));

  for (const assign of assignments) {
    const sat = state.satellites.get(assign.sat);
    if (!sat.online) {
      if (assign.mode !== "idle") {
        throw new Error(`${sat.id} is offline and may only idle`);
      }
      continue;
    }
    if (assign.mode === "idle") {
      applyIdle(mission, sat, eclipsed.has(sat.id));
      continue;
    }
    if (assign.mode === "charge") {
      applyCharge(mission, sat, eclipsed.has(sat.id));
      continue;
    }
    if (assign.mode === "radiate") {
      applyRadiate(mission, sat);
      continue;
    }
    if (assign.mode === "image") {
      if (imagedTargets.has(assign.target)) {
        throw new Error(`target ${assign.target} imaged twice in one epoch`);
      }
      const quality = visibility.get(`${sat.id}\0${assign.target}`);
      applyImage(state, sat, assign.target, quality);
      imagedTargets.add(assign.target);
      continue;
    }
    if (outages.has(assign.station)) {
      throw new Error(`station ${assign.station} is in outage`);
    }
    if (!contacts.has(`${sat.id}\0${assign.station}`)) {
      throw new Error(`${sat.id} has no contact with ${assign.station}`);
    }
    applyDownlink(state, sat, assign.station, bandwidthLeft, stationClaimed);
  }

  for (const sat of state.satellites.values()) {
    if (sat.heat > mission.heat_cap || sat.battery < 0 || sat.storage < 0) {
      fail(state, "resource_breach");
      return observeMission(state);
    }
    if (sat.heat === mission.heat_cap) {
      sat.online = false;
    }
  }

  for (const target of state.targets.values()) {
    if (
      target.mandatory &&
      target.status !== "downlinked" &&
      target.deadline === state.epoch
    ) {
      fail(state, "missed_deadline");
      return observeMission(state);
    }
  }

  state.epoch += 1;
  finalizeScore(state);

  if (state.epoch >= mission.epochs) {
    const allMandatory = [...state.targets.values()].every(
      (target) => !target.mandatory || target.status === "downlinked",
    );
    if (!allMandatory) {
      fail(state, "incomplete_mandate");
      return observeMission(state);
    }
    if (state.score < mission.minimum_score) {
      fail(state, "score_short");
      return observeMission(state);
    }
    state.status = "complete";
    state.end_reason = "fleet_victorious";
  }

  return observeMission(state);
}
