package com.harbor.fuel.model

final case class WeatherScenario(
  scenario: String,
  windSpeedMph: Double,
  fuelMoisture1hrPct: Double,
  fuelMoisture10hrPct: Double,
  fuelMoisture100hrPct: Double,
  fuelMoistureLivePct: Double,
)
