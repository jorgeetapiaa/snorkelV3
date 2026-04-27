package com.harbor.fuel.model

final case class FuelModel(
  fuelModelId: String,
  fuelBedDepthFt: Double,
  moistureOfExtinctionPct: Double,
  load1hrTonAc: Double,
  load10hrTonAc: Double,
  load100hrTonAc: Double,
  loadLiveHerbaceousTonAc: Double,
  loadLiveWoodyTonAc: Double,
  sav1hr: Double,
  savLiveHerbaceous: Double,
  savLiveWoody: Double,
  heatContentBtuLb: Double,
  totalMineralPct: Double,
  effectiveMineralPct: Double,
  particleDensityLbFt3: Double,
)
