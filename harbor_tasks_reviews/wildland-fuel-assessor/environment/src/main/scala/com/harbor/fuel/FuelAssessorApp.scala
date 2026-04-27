package com.harbor.fuel

import com.harbor.fuel.io.{FuelModelLoader, Hdf5Reader, Hdf5Writer, PlotLoader}
import com.harbor.fuel.classify.FuelModelClassifier
import com.harbor.fuel.compute.{FuelLoadCalculator, RothermelModel}
import com.harbor.fuel.report.AssessmentReport

object FuelAssessorApp:
  def main(args: Array[String]): Unit =
    if args.isEmpty then
      System.err.println("usage: fuel-assessor <ingest|compute|report>")
      sys.exit(2)
    args(0) match
      case "ingest"  => runIngest()
      case "compute" => runCompute()
      case "report"  => runReport()
      case other =>
        System.err.println(s"unknown subcommand: $other")
        sys.exit(2)

  def runIngest(): Unit =
    val plots      = PlotLoader.loadAll("/app/data/plots")
    val fuelModels = FuelModelLoader.loadAll("/app/data/fuel_models")
    Hdf5Writer.writePlotSurveys("/app/output/plot_surveys.h5", plots)
    Hdf5Writer.writeFuelModels("/app/output/fuel_models.h5",   fuelModels)

  def runCompute(): Unit =
    val plots      = Hdf5Reader.readPlotSurveys("/app/output/plot_surveys.h5")
    val fuelModels = Hdf5Reader.readFuelModels("/app/output/fuel_models.h5")
    val scenarios  = PlotLoader.loadScenarios("/app/data/weather")
    val assigned   = FuelModelClassifier.classifyAll(plots)
    FuelLoadCalculator.writePlotLoads("/app/output/plot_loads.csv", plots, assigned)
    RothermelModel.writeFireBehavior("/app/output/fire_behavior.csv", plots, assigned, fuelModels, scenarios)

  def runReport(): Unit =
    AssessmentReport.writeReport(
      "/app/output/assessment_report.json",
      "/app/data/structures/structures.json",
      "/app/output/plot_surveys.h5",
      "/app/output/fire_behavior.csv",
    )
