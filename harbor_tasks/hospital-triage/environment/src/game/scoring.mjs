import {
  chooseImagingBay,
  chooseTreatmentRoom,
  chooseClinician,
  chooseTraumaBay,
  surgePatients,
} from "./strategy.mjs";
import { bayDistance } from "./hospital.mjs";

function round2(value) {
  return Math.round(value * 100) / 100;
}

function makeClinicianLoads(clinicians) {
  return new Map(clinicians.map((clinician) => [clinician.id, 0]));
}

function playSurge(cfg, surge, strategy) {
  const conditionById = new Map(cfg.conditions.map((item) => [item.id, item]));
  const ordered = surgePatients(cfg, surge, strategy);
  const clinicianLoads = makeClinicianLoads(cfg.clinicians);
  const roomLoads = new Map();
  const imagingLoads = new Map();
  const traumaLoads = new Map();
  const assignments = [];
  const batchSize = Math.max(1, Number(strategy.rotation_batch_size) || 1);
  let score = 0;
  let seen = 0;
  let criticalOnTime = 0;
  let transportTotal = 0;
  let roomCongestionEvents = 0;
  let imagingBacklogEvents = 0;
  let deteriorationEvents = 0;
  let lateEvents = 0;

  const groupSize = Math.max(1, Math.min(batchSize, cfg.clinicians.length));

  ordered.forEach((patient, index) => {
    const condition = conditionById.get(patient.condition_id);
    const clinician = chooseClinician(cfg.clinicians, patient, condition, clinicianLoads, strategy);
    const room = chooseTreatmentRoom(cfg.treatment_rooms, condition, clinician, strategy);
    const imaging = chooseImagingBay(cfg.imaging_bays, condition, clinician, strategy);
    const trauma = chooseTraumaBay(cfg.trauma_bays, condition, strategy);
    const slot = Math.floor(index / groupSize);
    const roomKey = `${slot}:${room.id}`;
    const imagingKey = `${slot}:${imaging.id}`;
    const traumaKey = trauma ? `${slot}:${trauma.id}` : null;
    const roomLoad = (roomLoads.get(roomKey) ?? 0) + patient.case_load;
    const imagingLoad = (imagingLoads.get(imagingKey) ?? 0) + patient.case_load;
    const traumaLoad = traumaKey ? (traumaLoads.get(traumaKey) ?? 0) + patient.case_load : 0;
    roomLoads.set(roomKey, roomLoad);
    imagingLoads.set(imagingKey, imagingLoad);
    if (traumaKey) traumaLoads.set(traumaKey, traumaLoad);
    const roomCongestion = Math.max(0, roomLoad - room.throughput);
    const imagingCongestion = Math.max(0, imagingLoad - imaging.throughput);
    const traumaCongestion = trauma ? Math.max(0, traumaLoad - trauma.capacity) : 0;
    const transport = bayDistance(clinician, room)
      + bayDistance(room, imaging)
      + (trauma ? bayDistance(imaging, trauma) : 0)
      + bayDistance(trauma ?? imaging, cfg.triage_desk);
    // A patient only earns its bonuses if a clinician reaches it before its
    // stability deadline. The slot a patient lands in is driven by where the
    // strategy orders it and how the rotation batches clinicians, and congestion
    // pushes that start later, so on-time care is what the strategy controls.
    const startSlot = slot + roomCongestion + imagingCongestion + (condition.needs_trauma ? traumaCongestion : 0);
    const onTime = startSlot <= patient.stability_deadline;
    const late = onTime ? 0 : 1;
    const deteriorated = !condition.needs_trauma || onTime
      ? 0
      : (startSlot - patient.stability_deadline > condition.monitoring_load ? 1 : 0);
    const patientPoints = (
      patient.case_load * cfg.scoring.care_bonus
      + (onTime ? cfg.scoring.on_time_bonus : 0)
      + (onTime && patient.critical ? cfg.scoring.critical_bonus : 0)
      + (onTime && patient.arrival === "ambulance" ? cfg.scoring.ambulance_bonus : 0)
      - transport * cfg.scoring.transport_cost
      - roomCongestion * cfg.scoring.room_congestion_penalty
      - imagingCongestion * cfg.scoring.imaging_backlog_penalty
      - deteriorated * cfg.scoring.deterioration_penalty
      - late * cfg.scoring.late_penalty
    );
    score += patientPoints;
    seen += patient.case_load;
    criticalOnTime += patient.critical && onTime ? 1 : 0;
    transportTotal += transport;
    roomCongestionEvents += roomCongestion;
    imagingBacklogEvents += imagingCongestion;
    deteriorationEvents += deteriorated;
    lateEvents += late;
    clinicianLoads.set(clinician.id, (clinicianLoads.get(clinician.id) ?? 0) + patient.case_load);
    assignments.push({
      patient_id: patient.id,
      tag: patient.tag,
      clinician_id: clinician.id,
      room_id: room.id,
      imaging_id: imaging.id,
      trauma_id: trauma?.id ?? null,
      department: patient.department,
      case_load: patient.case_load,
      transport,
      room_congestion: roomCongestion,
      imaging_backlog: imagingCongestion,
      deteriorated: !!deteriorated,
      late: !!late,
      score: Math.round(patientPoints),
    });
  });

  const cleared = lateEvents === 0 && deteriorationEvents === 0 && ordered.length > 0;
  if (cleared) score += cfg.scoring.surge_cleared_bonus;
  return {
    surge: surge.surge,
    cleared,
    patients: ordered.length,
    seen,
    critical_on_time: criticalOnTime,
    transport: transportTotal,
    room_congestion_events: roomCongestionEvents,
    imaging_backlog_events: imagingBacklogEvents,
    deterioration_events: deteriorationEvents,
    late_events: lateEvents,
    score: Math.round(score),
    assignments,
  };
}

export function evaluateStrategy(cfg, strategy) {
  const surges = cfg.scheduled_surges.map((surge) => playSurge(cfg, surge, strategy));
  const cleared = surges.filter((surge) => surge.cleared).length;
  const score = surges.reduce((sum, surge) => sum + surge.score, 0);
  const seen = surges.reduce((sum, surge) => sum + surge.seen, 0);
  const transport = surges.reduce((sum, surge) => sum + surge.transport, 0);
  const roomCongestionEvents = surges.reduce((sum, surge) => sum + surge.room_congestion_events, 0);
  const imagingBacklogEvents = surges.reduce((sum, surge) => sum + surge.imaging_backlog_events, 0);
  const deteriorationEvents = surges.reduce((sum, surge) => sum + surge.deterioration_events, 0);
  const throughputIndex = round2((seen * 10 + cleared * 25) / Math.max(1, surges.length));
  return {
    status: "complete",
    end_reason: "submitted_strategy",
    score,
    cleared,
    failed: surges.length - cleared,
    patients_seen: seen,
    throughput_index: throughputIndex,
    average_transport: round2(transport / Math.max(1, surges.length)),
    room_congestion_events: roomCongestionEvents,
    imaging_backlog_events: imagingBacklogEvents,
    deterioration_events: deteriorationEvents,
    surges,
  };
}
