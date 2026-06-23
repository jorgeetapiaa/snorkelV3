import { ASSIGNMENT_MODES, DEPARTMENTS, bayDistance } from "./hospital.mjs";

function num(weights, name, fallback) {
  const value = weights?.[name];
  return Number.isFinite(value) ? value : fallback;
}

function departmentRank(strategy, department) {
  const priority = Array.isArray(strategy.department_priority) ? strategy.department_priority : [];
  const index = priority.indexOf(department);
  return index === -1 ? DEPARTMENTS.length : index;
}

function patientScore(patient, condition, strategy) {
  const weights = strategy.weights ?? {};
  return (
    (patient.critical ? num(weights, "critical_bonus", 30) : 0)
    + (patient.arrival === "ambulance" ? num(weights, "ambulance_bonus", 20) : 0)
    + condition.severity * num(weights, "treatment_bonus", 14)
    - departmentRank(strategy, patient.department) * 10
    - condition.treatment_load * 2
    - condition.imaging_load
  );
}

export function surgePatients(cfg, surge, strategy) {
  const conditionById = new Map(cfg.conditions.map((item) => [item.id, item]));
  return [...surge.patients].sort((a, b) => {
    const scoreDelta = patientScore(b, conditionById.get(b.condition_id), strategy)
      - patientScore(a, conditionById.get(a.condition_id), strategy);
    return scoreDelta || a.id.localeCompare(b.id);
  });
}

function modeFor(strategy, clinician) {
  const mode = strategy.clinician_assignments?.[clinician.profile];
  return ASSIGNMENT_MODES.includes(mode)
    ? mode
    : (clinician.profile === "specialist" ? "stabilize_first" : clinician.profile === "nurse" ? "critical_first" : "treat_first");
}

export function clinicianSuitability(clinician, patient, condition, loads, strategy) {
  const weights = strategy.weights ?? {};
  const mode = modeFor(strategy, clinician);
  let score = 0;
  if (mode === "treat_first") score += condition.treatment_load * 8;
  if (mode === "diagnose_first") score += condition.imaging_load * 8;
  if (mode === "critical_first" && patient.critical) score += 42;
  if (mode === "stabilize_first" && condition.needs_trauma) score += condition.monitoring_load * 10;
  if (mode === "rotation_first") score += clinician.pace * 6 + clinician.skill * 4;
  if (mode === "balanced") score += clinician.skill * 6 + clinician.pace * 4;
  score += clinician.department === condition.department ? 20 : -12;
  score -= (loads.get(clinician.id) ?? 0) * 5;
  score -= departmentRank(strategy, condition.department) * 4;
  score += num(weights, "treatment_bonus", 14) / 10;
  return score;
}

export function chooseClinician(clinicians, patient, condition, loads, strategy) {
  return [...clinicians].sort((a, b) => (
    clinicianSuitability(b, patient, condition, loads, strategy)
    - clinicianSuitability(a, patient, condition, loads, strategy)
  ) || a.id.localeCompare(b.id))[0];
}

export function chooseTreatmentRoom(rooms, condition, from, strategy) {
  const preferred = strategy.weights?.treatment_bonus ?? 14;
  const pool = rooms.filter((room) => room.department === condition.department);
  const candidates = pool.length ? pool : rooms;
  return [...candidates].sort((a, b) => {
    const scoreA = bayDistance(from, a) - preferred / 15;
    const scoreB = bayDistance(from, b) - preferred / 15;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseImagingBay(bays, condition, from, strategy) {
  const preferred = strategy.weights?.imaging_backlog_penalty ?? 24;
  const pool = bays.filter((bay) => bay.department === condition.department);
  const candidates = pool.length ? pool : bays;
  return [...candidates].sort((a, b) => {
    const scoreA = bayDistance(from, a) - preferred / 20;
    const scoreB = bayDistance(from, b) - preferred / 20;
    return scoreA - scoreB || a.id.localeCompare(b.id);
  })[0];
}

export function chooseTraumaBay(bays, condition, strategy) {
  if (!condition.needs_trauma) return null;
  const preferred = strategy.weights?.deterioration_penalty ?? 26;
  const pool = bays.filter((bay) => bay.department === condition.department || bay.department === DEPARTMENTS[0]);
  const candidates = pool.length ? pool : bays;
  return [...candidates].sort((a, b) => {
    const scoreA = a.capacity * 4 - preferred / 10;
    const scoreB = b.capacity * 4 - preferred / 10;
    return scoreB - scoreA || a.id.localeCompare(b.id);
  })[0];
}
