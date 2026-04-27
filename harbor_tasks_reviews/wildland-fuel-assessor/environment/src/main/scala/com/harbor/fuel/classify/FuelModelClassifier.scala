package com.harbor.fuel.classify

import com.harbor.fuel.model.PlotSurvey

object FuelModelClassifier:
  def classifyAll(plots: Seq[PlotSurvey]): Map[String, String] =
    throw new NotImplementedError("FuelModelClassifier.classifyAll")
