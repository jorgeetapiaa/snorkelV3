package com.harbor.fuel.compute

import com.harbor.fuel.model.{FuelModel, PlotSurvey, WeatherScenario}

object RothermelModel:
  def writeFireBehavior(
    path: String,
    plots: Seq[PlotSurvey],
    assigned: Map[String, String],
    fuelModels: Map[String, FuelModel],
    scenarios: Seq[WeatherScenario],
  ): Unit =
    throw new NotImplementedError("RothermelModel.writeFireBehavior")
