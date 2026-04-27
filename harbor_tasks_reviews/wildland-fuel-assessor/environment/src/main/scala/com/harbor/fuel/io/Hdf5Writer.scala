package com.harbor.fuel.io

import com.harbor.fuel.model.{FuelModel, PlotSurvey}

object Hdf5Writer:
  def writePlotSurveys(path: String, plots: Seq[PlotSurvey]): Unit =
    throw new NotImplementedError("Hdf5Writer.writePlotSurveys")

  def writeFuelModels(path: String, models: Seq[FuelModel]): Unit =
    throw new NotImplementedError("Hdf5Writer.writeFuelModels")
