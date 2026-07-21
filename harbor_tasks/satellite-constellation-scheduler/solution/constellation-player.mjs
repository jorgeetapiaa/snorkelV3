const localLayout = import.meta.url.includes("/solution/");
const engineUrl = new URL(
  localLayout ? "../environment/constellation/engine.mjs" : "./constellation/engine.mjs",
  import.meta.url,
);

const { applyTurn, createMission, observeMission } = await import(engineUrl);

const planCache = new Map();

function missionFromObservation(observation) {
  return {
    mission_id: observation.mission_id,
    epochs: observation.epochs,
    minimum_score: observation.minimum_score,
    battery_cap: observation.caps.battery,
    heat_cap: observation.caps.heat,
    storage_cap: observation.caps.storage,
    charge_rate: observation.rates.charge,
    idle_drain: observation.rates.idle_drain,
    radiate_cool: observation.rates.radiate_cool,
    radiate_cost: observation.rates.radiate_cost,
    image_cost: observation.rates.image_cost,
    image_heat: observation.rates.image_heat,
    downlink_cost: observation.rates.downlink_cost,
    downlink_heat: observation.rates.downlink_heat,
    satellites: observation.satellites.map((sat) => ({
      id: sat.id,
      battery: sat.battery,
      heat: sat.heat,
      storage: 0,
    })),
    stations: observation.stations.map((station) => ({ ...station })),
    targets: observation.targets.map((target) => ({
      id: target.id,
      priority: target.priority,
      data_size: target.data_size,
      deadline: target.deadline,
      mandatory: target.mandatory,
    })),
    timeline: observation.timeline.map((slot) => ({
      eclipse: [...slot.eclipse],
      visibility: slot.visibility.map((row) => ({ ...row })),
      contacts: slot.contacts.map((row) => ({ ...row })),
      outages: [...slot.outages],
    })),
  };
}

function urgency(target, epoch) {
  const slack = target.deadline - epoch;
  const mandate = target.mandatory ? 1000 : 0;
  return mandate + target.priority * 10 - slack * 15;
}

function buildGreedyTurn(observation, prefs) {
  const assignments = [];
  const claimedStations = new Set();
  const claimedTargets = new Set();
  const eclipsed = new Set(observation.now.eclipse);
  const outages = new Set(observation.now.outages);
  const openTargets = new Map(
    observation.targets
      .filter((target) => target.status === "open")
      .map((target) => [target.id, target]),
  );

  const sats = [...observation.satellites].sort((left, right) => {
    if (prefs.drainFirst && left.packets.length !== right.packets.length) {
      return right.packets.length - left.packets.length;
    }
    if (left.battery !== right.battery) return left.battery - right.battery;
    return left.id.localeCompare(right.id);
  });

  for (const sat of sats) {
    if (!sat.online) {
      assignments.push({ sat: sat.id, mode: "idle" });
      continue;
    }

    const heatRoom = observation.caps.heat - sat.heat;
    const needCool = sat.heat >= prefs.heatTrigger;
    const needPower = sat.battery <= prefs.batteryFloor;

    if (needCool && sat.battery >= observation.rates.radiate_cost) {
      assignments.push({ sat: sat.id, mode: "radiate" });
      continue;
    }

    const pending = [...sat.packets].sort((left, right) => {
      if (left.deadline !== right.deadline) return left.deadline - right.deadline;
      return right.priority - left.priority;
    });
    const contactOptions = observation.now.contacts.filter(
      (entry) =>
        entry.sat === sat.id &&
        !outages.has(entry.station) &&
        !claimedStations.has(entry.station),
    );
    const urgentDownlink =
      pending.some((packet) => packet.deadline - observation.epoch <= prefs.downlinkSlack) ||
      sat.storage >= prefs.storageTrigger ||
      prefs.preferDownlink;
    if (
      pending.length > 0 &&
      contactOptions.length > 0 &&
      sat.battery >= observation.rates.downlink_cost &&
      heatRoom >= observation.rates.downlink_heat &&
      urgentDownlink
    ) {
      const station = contactOptions.sort((left, right) =>
        left.station.localeCompare(right.station),
      )[0].station;
      claimedStations.add(station);
      assignments.push({ sat: sat.id, mode: "downlink", station });
      continue;
    }

    const imageOptions = observation.now.visibility
      .filter(
        (entry) =>
          entry.sat === sat.id &&
          openTargets.has(entry.target) &&
          !claimedTargets.has(entry.target),
      )
      .map((entry) => ({ ...entry, targetInfo: openTargets.get(entry.target) }))
      .filter(
        (entry) =>
          sat.battery >= observation.rates.image_cost &&
          sat.storage + entry.targetInfo.data_size <= observation.caps.storage &&
          heatRoom >= observation.rates.image_heat,
      )
      .sort((left, right) => {
        const leftScore = urgency(left.targetInfo, observation.epoch) + left.quality * 3;
        const rightScore = urgency(right.targetInfo, observation.epoch) + right.quality * 3;
        if (leftScore !== rightScore) return rightScore - leftScore;
        return left.target.localeCompare(right.target);
      });

    if (imageOptions.length > 0 && (!needPower || prefs.imageDespiteLowPower)) {
      const choice = imageOptions[0];
      claimedTargets.add(choice.target);
      assignments.push({ sat: sat.id, mode: "image", target: choice.target });
      continue;
    }

    if (needPower || prefs.chargeBias) {
      assignments.push({
        sat: sat.id,
        mode: eclipsed.has(sat.id) ? "idle" : "charge",
      });
      continue;
    }

    if (!eclipsed.has(sat.id) && sat.battery < observation.caps.battery - 2) {
      assignments.push({ sat: sat.id, mode: "charge" });
      continue;
    }

    assignments.push({ sat: sat.id, mode: "idle" });
  }

  return { assignments };
}

const PREF_GRID = [
  {
    heatTrigger: 8,
    batteryFloor: 18,
    downlinkSlack: 2,
    storageTrigger: 8,
    preferDownlink: true,
    drainFirst: true,
    chargeBias: false,
    imageDespiteLowPower: false,
  },
  {
    heatTrigger: 10,
    batteryFloor: 14,
    downlinkSlack: 3,
    storageTrigger: 10,
    preferDownlink: true,
    drainFirst: true,
    chargeBias: false,
    imageDespiteLowPower: true,
  },
  {
    heatTrigger: 7,
    batteryFloor: 22,
    downlinkSlack: 1,
    storageTrigger: 6,
    preferDownlink: true,
    drainFirst: false,
    chargeBias: true,
    imageDespiteLowPower: false,
  },
  {
    heatTrigger: 9,
    batteryFloor: 16,
    downlinkSlack: 4,
    storageTrigger: 12,
    preferDownlink: false,
    drainFirst: true,
    chargeBias: false,
    imageDespiteLowPower: true,
  },
  {
    heatTrigger: 6,
    batteryFloor: 20,
    downlinkSlack: 2,
    storageTrigger: 4,
    preferDownlink: true,
    drainFirst: true,
    chargeBias: false,
    imageDespiteLowPower: true,
  },
];

function simulateWithPrefs(mission, prefs) {
  const state = createMission(mission);
  const turns = [];
  while (state.status === "active") {
    const observation = observeMission(state);
    const turn = buildGreedyTurn(observation, prefs);
    turns.push(turn);
    try {
      applyTurn(state, turn);
    } catch {
      return null;
    }
  }
  if (state.status !== "complete" || state.end_reason !== "fleet_victorious") {
    return null;
  }
  return { turns, score: state.score };
}

function planMission(mission) {
  let best = null;
  for (const prefs of PREF_GRID) {
    const result = simulateWithPrefs(mission, prefs);
    if (!result) continue;
    if (!best || result.score > best.score) {
      best = { prefs, turns: result.turns, score: result.score };
    }
  }
  if (!best) {
    return { prefs: PREF_GRID[0], turns: null, cursor: 0 };
  }
  return { prefs: best.prefs, turns: best.turns, cursor: 0 };
}

export function playTurn(observation) {
  if (observation.status !== "active") {
    return {
      assignments: observation.satellites.map((sat) => ({ sat: sat.id, mode: "idle" })),
    };
  }

  let plan = planCache.get(observation.mission_id);
  if (!plan) {
    const mission = missionFromObservation(observation);
    // Restore starting batteries/heat from the first observation if we are at epoch 0.
    if (observation.epoch === 0) {
      mission.satellites = observation.satellites.map((sat) => ({
        id: sat.id,
        battery: sat.battery,
        heat: sat.heat,
        storage: 0,
      }));
    }
    plan = planMission(mission);
    planCache.set(observation.mission_id, plan);
  }

  if (plan.turns && observation.epoch < plan.turns.length) {
    return plan.turns[observation.epoch];
  }

  return buildGreedyTurn(observation, plan.prefs);
}
