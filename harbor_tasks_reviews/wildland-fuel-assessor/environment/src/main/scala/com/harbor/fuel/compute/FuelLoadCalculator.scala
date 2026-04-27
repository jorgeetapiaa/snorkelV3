package com.harbor.fuel.compute

import com.harbor.fuel.model.PlotSurvey

object FuelLoadCalculator:
  def writePlotLoads(
    path: String,
    plots: Seq[PlotSurvey],
    assigned: Map[String, String],
  ): Unit =
    throw new NotImplementedError("FuelLoadCalculator.writePlotLoads")
