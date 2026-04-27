package com.harbor.fuel.io

import com.harbor.fuel.model.{PlotSurvey, WeatherScenario}

object PlotLoader:
  def loadAll(dir: String): Seq[PlotSurvey] =
    throw new NotImplementedError("PlotLoader.loadAll")

  def loadScenarios(dir: String): Seq[WeatherScenario] =
    throw new NotImplementedError("PlotLoader.loadScenarios")
