import { clone } from "../util/clone.mjs";
import { buildPatientSurges, buildHospital, DEPARTMENTS, publicConditionSummary } from "./hospital.mjs";

const LEVELS = {
  1: {
    level: 1,
    name: "Morning Shift",
    condition_count: 10,
    clinician_count: 3,
    treatment_rooms_per_department: 1,
    imaging_bays_per_department: 1,
    trauma_bay_count: 2,
    triage_lanes: 2,
    patient_surges: 12,
    patients_per_surge: 10,
    critical_rate: 0.28,
    treatment_throughput: 3,
    imaging_throughput: 3,
    trauma_capacity: 2,
    trauma_care_rate: 2,
    minimum_score: 4200,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 55,
      critical_bonus: 40,
      ambulance_bonus: 30,
      surge_cleared_bonus: 160,
      transport_cost: 2,
      room_congestion_penalty: 40,
      imaging_backlog_penalty: 35,
      deterioration_penalty: 60,
      late_penalty: 50,
    },
  },
  2: {
    level: 2,
    name: "Evening Rush",
    condition_count: 12,
    clinician_count: 5,
    treatment_rooms_per_department: 1,
    imaging_bays_per_department: 1,
    trauma_bay_count: 3,
    triage_lanes: 3,
    patient_surges: 16,
    patients_per_surge: 10,
    critical_rate: 0.3,
    treatment_throughput: 3,
    imaging_throughput: 3,
    trauma_capacity: 3,
    trauma_care_rate: 2,
    minimum_score: 4300,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 40,
      critical_bonus: 40,
      ambulance_bonus: 30,
      surge_cleared_bonus: 150,
      transport_cost: 2,
      room_congestion_penalty: 45,
      imaging_backlog_penalty: 40,
      deterioration_penalty: 70,
      late_penalty: 55,
    },
  },
  3: {
    level: 3,
    name: "Mass Casualty Weekend",
    condition_count: 12,
    clinician_count: 8,
    treatment_rooms_per_department: 2,
    imaging_bays_per_department: 2,
    trauma_bay_count: 4,
    triage_lanes: 4,
    patient_surges: 22,
    patients_per_surge: 13,
    critical_rate: 0.36,
    treatment_throughput: 4,
    imaging_throughput: 4,
    trauma_capacity: 4,
    trauma_care_rate: 3,
    minimum_score: 12800,
    scoring: {
      care_bonus: 10,
      on_time_bonus: 40,
      critical_bonus: 40,
      ambulance_bonus: 30,
      surge_cleared_bonus: 180,
      transport_cost: 2,
      room_congestion_penalty: 50,
      imaging_backlog_penalty: 45,
      deterioration_penalty: 80,
      late_penalty: 60,
    },
  },
};

export function levelConfig(level, seed = 0) {
  const base = LEVELS[Number(level)];
  if (!base) throw new Error(`unknown Hospital Triage level ${level}`);
  const cfg = clone(base);
  const hospital = buildHospital(cfg, Number(seed) + cfg.level * 1009);
  Object.assign(cfg, hospital);
  cfg.allowed_departments = [...DEPARTMENTS];
  cfg.condition_summary = publicConditionSummary(cfg.conditions);
  cfg.patient_surge_count = cfg.patient_surges;
  cfg.scheduled_surges = buildPatientSurges(cfg, cfg.conditions, Number(seed) + cfg.level * 7919);
  cfg.patient_count = cfg.scheduled_surges.reduce((sum, surge) => sum + surge.patients.length, 0);
  return cfg;
}
