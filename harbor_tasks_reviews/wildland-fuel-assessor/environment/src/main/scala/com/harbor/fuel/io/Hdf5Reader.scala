package com.harbor.fuel.io

import com.harbor.fuel.model.{FuelModel, PlotSurvey}

object Hdf5Reader:
  def readPlotSurveys(path: String): Seq[PlotSurvey] =
    throw new NotImplementedError("Hdf5Reader.readPlotSurveys")

  def readFuelModels(path: String): Map[String, FuelModel] =
    throw new NotImplementedError("Hdf5Reader.readFuelModels")
