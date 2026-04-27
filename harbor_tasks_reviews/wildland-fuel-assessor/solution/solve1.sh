#!/bin/bash
set -euo pipefail

mkdir -p /app/output

cat > /app/src/main/scala/com/harbor/fuel/io/PlotLoader.scala << 'EOF'
package com.harbor.fuel.io

import com.harbor.fuel.model.{PlotSurvey, WeatherScenario}
import java.nio.file.{Files, Path, Paths}
import scala.jdk.CollectionConverters.*

object PlotLoader:
  def loadAll(dir: String): Seq[PlotSurvey] =
    val files = Files.list(Paths.get(dir)).iterator().asScala.toVector
      .filter(_.toString.endsWith(".json"))
    files.map(readPlot).sortBy(_.plotId)

  def loadScenarios(dir: String): Seq[WeatherScenario] =
    val files = Files.list(Paths.get(dir)).iterator().asScala.toVector
      .filter(_.toString.endsWith(".json"))
    files.map(readScenario).sortBy(_.scenario)

  private def readPlot(p: Path): PlotSurvey =
    val j = ujson.read(Files.readString(p))
    PlotSurvey(
      plotId            = j("plot_id").str,
      longitude         = j("longitude").num,
      latitude          = j("latitude").num,
      elevationM        = j("elevation_m").num,
      slopePct          = j("slope_pct").num,
      canopyCoverPct    = j("canopy_cover_pct").num,
      canopyHeightM     = j("canopy_height_m").num,
      canopyBaseHeightM = j("canopy_base_height_m").num,
      shrubCoverPct     = j("shrub_cover_pct").num,
      shrubHeightM      = j("shrub_height_m").num,
      grassCoverPct     = j("grass_cover_pct").num,
      grassHeightM      = j("grass_height_m").num,
      litterDepthCm     = j("litter_depth_cm").num,
      duffDepthCm       = j("duff_depth_cm").num,
      cwd1hr            = j("cwd_1hr_count").num.toLong,
      cwd10hr           = j("cwd_10hr_count").num.toLong,
      cwd100hr          = j("cwd_100hr_count").num.toLong,
      cwd1000hr         = j("cwd_1000hr_count").num.toLong,
    )

  private def readScenario(p: Path): WeatherScenario =
    val j = ujson.read(Files.readString(p))
    WeatherScenario(
      scenario             = j("scenario").str,
      windSpeedMph         = j("wind_speed_mph").num,
      fuelMoisture1hrPct   = j("fuel_moisture_1hr_pct").num,
      fuelMoisture10hrPct  = j("fuel_moisture_10hr_pct").num,
      fuelMoisture100hrPct = j("fuel_moisture_100hr_pct").num,
      fuelMoistureLivePct  = j("fuel_moisture_live_pct").num,
    )
EOF

cat > /app/src/main/scala/com/harbor/fuel/io/FuelModelLoader.scala << 'EOF'
package com.harbor.fuel.io

import com.harbor.fuel.model.FuelModel
import java.nio.file.{Files, Path, Paths}
import scala.jdk.CollectionConverters.*

object FuelModelLoader:
  def loadAll(dir: String): Seq[FuelModel] =
    val files = Files.list(Paths.get(dir)).iterator().asScala.toVector
      .filter(_.toString.endsWith(".json"))
    files.map(readModel).sortBy(_.fuelModelId)

  private def readModel(p: Path): FuelModel =
    val j = ujson.read(Files.readString(p))
    FuelModel(
      fuelModelId             = j("fuel_model_id").str,
      fuelBedDepthFt          = j("fuel_bed_depth_ft").num,
      moistureOfExtinctionPct = j("moisture_of_extinction_pct").num,
      load1hrTonAc            = j("load_1hr_ton_ac").num,
      load10hrTonAc           = j("load_10hr_ton_ac").num,
      load100hrTonAc          = j("load_100hr_ton_ac").num,
      loadLiveHerbaceousTonAc = j("load_live_herbaceous_ton_ac").num,
      loadLiveWoodyTonAc      = j("load_live_woody_ton_ac").num,
      sav1hr                  = j("sav_1hr").num,
      savLiveHerbaceous       = j("sav_live_herbaceous").num,
      savLiveWoody            = j("sav_live_woody").num,
      heatContentBtuLb        = j("heat_content_btu_lb").num,
      totalMineralPct         = j("total_mineral_pct").num,
      effectiveMineralPct     = j("effective_mineral_pct").num,
      particleDensityLbFt3    = j("particle_density_lb_ft3").num,
    )
EOF

cat > /app/src/main/scala/com/harbor/fuel/io/Hdf5Writer.scala << 'EOF'
package com.harbor.fuel.io

import com.harbor.fuel.model.{FuelModel, PlotSurvey}
import io.jhdf.HdfFile
import java.nio.file.{Files, Paths}

object Hdf5Writer:
  def writePlotSurveys(path: String, plots: Seq[PlotSurvey]): Unit =
    val p = Paths.get(path)
    Files.deleteIfExists(p)
    val w = HdfFile.write(p)
    try
      val g = w.putGroup("plots")
      g.putDataset("plot_id",              plots.map(_.plotId).toArray)
      g.putDataset("longitude",            plots.map(_.longitude).toArray)
      g.putDataset("latitude",             plots.map(_.latitude).toArray)
      g.putDataset("elevation_m",          plots.map(_.elevationM).toArray)
      g.putDataset("slope_pct",            plots.map(_.slopePct).toArray)
      g.putDataset("canopy_cover_pct",     plots.map(_.canopyCoverPct).toArray)
      g.putDataset("canopy_height_m",      plots.map(_.canopyHeightM).toArray)
      g.putDataset("canopy_base_height_m", plots.map(_.canopyBaseHeightM).toArray)
      g.putDataset("shrub_cover_pct",      plots.map(_.shrubCoverPct).toArray)
      g.putDataset("shrub_height_m",       plots.map(_.shrubHeightM).toArray)
      g.putDataset("grass_cover_pct",      plots.map(_.grassCoverPct).toArray)
      g.putDataset("grass_height_m",       plots.map(_.grassHeightM).toArray)
      g.putDataset("litter_depth_cm",      plots.map(_.litterDepthCm).toArray)
      g.putDataset("duff_depth_cm",        plots.map(_.duffDepthCm).toArray)
      g.putDataset("cwd_1hr_count",        plots.map(_.cwd1hr).toArray)
      g.putDataset("cwd_10hr_count",       plots.map(_.cwd10hr).toArray)
      g.putDataset("cwd_100hr_count",      plots.map(_.cwd100hr).toArray)
      g.putDataset("cwd_1000hr_count",     plots.map(_.cwd1000hr).toArray)
    finally w.close()

  def writeFuelModels(path: String, models: Seq[FuelModel]): Unit =
    val p = Paths.get(path)
    Files.deleteIfExists(p)
    val w = HdfFile.write(p)
    try
      val root = w.putGroup("fuel_models")
      for m <- models do
        val g = root.putGroup(m.fuelModelId)
        g.putAttribute("fuel_model_id",                m.fuelModelId)
        g.putAttribute("fuel_bed_depth_ft",            m.fuelBedDepthFt)
        g.putAttribute("moisture_of_extinction_pct",   m.moistureOfExtinctionPct)
        g.putAttribute("load_1hr_ton_ac",              m.load1hrTonAc)
        g.putAttribute("load_10hr_ton_ac",             m.load10hrTonAc)
        g.putAttribute("load_100hr_ton_ac",            m.load100hrTonAc)
        g.putAttribute("load_live_herbaceous_ton_ac",  m.loadLiveHerbaceousTonAc)
        g.putAttribute("load_live_woody_ton_ac",       m.loadLiveWoodyTonAc)
        g.putAttribute("sav_1hr",                      m.sav1hr)
        g.putAttribute("sav_live_herbaceous",          m.savLiveHerbaceous)
        g.putAttribute("sav_live_woody",               m.savLiveWoody)
        g.putAttribute("heat_content_btu_lb",          m.heatContentBtuLb)
        g.putAttribute("total_mineral_pct",            m.totalMineralPct)
        g.putAttribute("effective_mineral_pct",        m.effectiveMineralPct)
        g.putAttribute("particle_density_lb_ft3",      m.particleDensityLbFt3)
    finally w.close()
EOF

cd /app && sbt --batch "run ingest"
