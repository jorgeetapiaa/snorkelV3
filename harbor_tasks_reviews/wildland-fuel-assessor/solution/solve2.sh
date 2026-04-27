#!/bin/bash
set -euo pipefail

cat > /app/src/main/scala/com/harbor/fuel/io/Hdf5Reader.scala << 'EOF'
package com.harbor.fuel.io

import com.harbor.fuel.model.{FuelModel, PlotSurvey}
import io.jhdf.HdfFile
import io.jhdf.api.{Group, Dataset}
import java.nio.file.Paths

object Hdf5Reader:
  def readPlotSurveys(path: String): Seq[PlotSurvey] =
    val file = new HdfFile(Paths.get(path))
    try
      val plots = file.getByPath("/plots").asInstanceOf[Group]
      val ids   = ds[Array[String]](plots, "plot_id")
      val lon   = ds[Array[Double]](plots, "longitude")
      val lat   = ds[Array[Double]](plots, "latitude")
      val elev  = ds[Array[Double]](plots, "elevation_m")
      val slp   = ds[Array[Double]](plots, "slope_pct")
      val ccp   = ds[Array[Double]](plots, "canopy_cover_pct")
      val chm   = ds[Array[Double]](plots, "canopy_height_m")
      val cbhm  = ds[Array[Double]](plots, "canopy_base_height_m")
      val scp   = ds[Array[Double]](plots, "shrub_cover_pct")
      val shm   = ds[Array[Double]](plots, "shrub_height_m")
      val gcp   = ds[Array[Double]](plots, "grass_cover_pct")
      val ghm   = ds[Array[Double]](plots, "grass_height_m")
      val ld    = ds[Array[Double]](plots, "litter_depth_cm")
      val dd    = ds[Array[Double]](plots, "duff_depth_cm")
      val c1    = ds[Array[Long]]  (plots, "cwd_1hr_count")
      val c10   = ds[Array[Long]]  (plots, "cwd_10hr_count")
      val c100  = ds[Array[Long]]  (plots, "cwd_100hr_count")
      val c1000 = ds[Array[Long]]  (plots, "cwd_1000hr_count")
      (0 until ids.length).map { i =>
        PlotSurvey(ids(i), lon(i), lat(i), elev(i), slp(i),
          ccp(i), chm(i), cbhm(i), scp(i), shm(i),
          gcp(i), ghm(i), ld(i), dd(i),
          c1(i), c10(i), c100(i), c1000(i))
      }
    finally file.close()

  def readFuelModels(path: String): Map[String, FuelModel] =
    val file = new HdfFile(Paths.get(path))
    try
      val root = file.getByPath("/fuel_models").asInstanceOf[Group]
      val children = root.getChildren
      val keys = {
        val it = children.keySet().iterator()
        val buf = scala.collection.mutable.ArrayBuffer.empty[String]
        while it.hasNext do buf += it.next()
        buf.toSeq
      }
      keys.map { k =>
        val g = children.get(k).asInstanceOf[Group]
        val fm = FuelModel(
          fuelModelId             = attrS(g, "fuel_model_id"),
          fuelBedDepthFt          = attrD(g, "fuel_bed_depth_ft"),
          moistureOfExtinctionPct = attrD(g, "moisture_of_extinction_pct"),
          load1hrTonAc            = attrD(g, "load_1hr_ton_ac"),
          load10hrTonAc           = attrD(g, "load_10hr_ton_ac"),
          load100hrTonAc          = attrD(g, "load_100hr_ton_ac"),
          loadLiveHerbaceousTonAc = attrD(g, "load_live_herbaceous_ton_ac"),
          loadLiveWoodyTonAc      = attrD(g, "load_live_woody_ton_ac"),
          sav1hr                  = attrD(g, "sav_1hr"),
          savLiveHerbaceous       = attrD(g, "sav_live_herbaceous"),
          savLiveWoody            = attrD(g, "sav_live_woody"),
          heatContentBtuLb        = attrD(g, "heat_content_btu_lb"),
          totalMineralPct         = attrD(g, "total_mineral_pct"),
          effectiveMineralPct     = attrD(g, "effective_mineral_pct"),
          particleDensityLbFt3    = attrD(g, "particle_density_lb_ft3"),
        )
        fm.fuelModelId -> fm
      }.toMap
    finally file.close()

  private def ds[T](g: Group, name: String): T =
    g.getChild(name).asInstanceOf[Dataset].getData.asInstanceOf[T]

  private def attrD(g: Group, name: String): Double =
    val raw = g.getAttribute(name).getData
    raw match
      case d: java.lang.Double  => d.doubleValue
      case f: java.lang.Float   => f.doubleValue
      case i: java.lang.Integer => i.doubleValue
      case l: java.lang.Long    => l.doubleValue
      case other => throw new RuntimeException(s"unexpected attribute type for $name: ${other.getClass}")

  private def attrS(g: Group, name: String): String =
    g.getAttribute(name).getData.asInstanceOf[String]
EOF

cat > /app/src/main/scala/com/harbor/fuel/classify/FuelModelClassifier.scala << 'EOF'
package com.harbor.fuel.classify

import com.harbor.fuel.model.PlotSurvey

object FuelModelClassifier:
  def classifyAll(plots: Seq[PlotSurvey]): Map[String, String] =
    plots.map(p => p.plotId -> classify(p)).toMap

  private def classify(p: PlotSurvey): String =
    if p.canopyCoverPct >= 50 && (p.shrubCoverPct >= 30 || p.grassCoverPct >= 30) then "TU5"
    else if p.canopyCoverPct >= 50                                                  then "TL3"
    else if p.shrubCoverPct >= 40 && p.shrubHeightM >= 2.0                          then "SH5"
    else if p.shrubCoverPct >= 40                                                   then "SH2"
    else if p.grassCoverPct >= 50 && p.grassHeightM >= 0.5                          then "GR2"
    else if p.grassCoverPct >= 50                                                   then "GR1"
    else                                                                                 "TL1"
EOF

cat > /app/src/main/scala/com/harbor/fuel/compute/FuelLoadCalculator.scala << 'EOF'
package com.harbor.fuel.compute

import com.harbor.fuel.model.PlotSurvey
import java.io.PrintWriter
import java.nio.file.{Files, Paths}

object FuelLoadCalculator:
  private val Header = "plot_id,fuel_model,load_1hr,load_10hr,load_100hr,load_1000hr,load_live_herb,load_live_woody"

  def writePlotLoads(
    path: String,
    plots: Seq[PlotSurvey],
    assigned: Map[String, String],
  ): Unit =
    Files.createDirectories(Paths.get(path).getParent)
    val out = new PrintWriter(path)
    try
      out.println(Header)
      for p <- plots.sortBy(_.plotId) do
        val l1  = 0.02   * p.litterDepthCm + 0.001 * p.cwd1hr
        val l10 = 0.025  * p.cwd10hr
        val l100 = 0.15  * p.cwd100hr
        val l1000 = 1.2  * p.cwd1000hr
        val lh = 0.0004  * p.grassCoverPct * p.grassHeightM
        val lw = 0.0015  * p.shrubCoverPct * p.shrubHeightM
        out.println(
          s"${p.plotId},${assigned(p.plotId)},${fmt(l1)},${fmt(l10)},${fmt(l100)},${fmt(l1000)},${fmt(lh)},${fmt(lw)}"
        )
    finally out.close()

  private def fmt(v: Double): String = f"$v%.4f"
EOF

cat > /app/src/main/scala/com/harbor/fuel/compute/RothermelModel.scala << 'EOF'
package com.harbor.fuel.compute

import com.harbor.fuel.model.{FuelModel, PlotSurvey, WeatherScenario}
import java.io.PrintWriter
import java.nio.file.{Files, Paths}
import scala.math.{exp, min, pow, sqrt}

object RothermelModel:
  private val Header =
    "plot_id,scenario,fuel_model,ros_ftmin,flame_length_ft,intensity_btu_ft_s"

  final case class Behavior(ros: Double, flame: Double, intensity: Double)

  def writeFireBehavior(
    path: String,
    plots: Seq[PlotSurvey],
    assigned: Map[String, String],
    fuelModels: Map[String, FuelModel],
    scenarios: Seq[WeatherScenario],
  ): Unit =
    Files.createDirectories(Paths.get(path).getParent)
    val out = new PrintWriter(path)
    try
      out.println(Header)
      val sorted = plots.sortBy(_.plotId)
      val sortedScen = scenarios.sortBy(_.scenario)
      for p <- sorted; s <- sortedScen do
        val fm = fuelModels(assigned(p.plotId))
        val b  = compute(fm, s)
        out.println(
          s"${p.plotId},${s.scenario},${fm.fuelModelId},${fmt(b.ros)},${fmt(b.flame)},${fmt(b.intensity)}"
        )
    finally out.close()

  def compute(fm: FuelModel, s: WeatherScenario): Behavior =
    val w0    = fm.load1hrTonAc * 2000.0 / 43560.0
    if w0 <= 0.0 then return Behavior(0.0, 0.0, 0.0)
    val sigma = fm.sav1hr
    val delta = fm.fuelBedDepthFt
    val Mx    = fm.moistureOfExtinctionPct / 100.0
    val h     = fm.heatContentBtuLb
    val ST    = fm.totalMineralPct / 100.0
    val Se    = fm.effectiveMineralPct / 100.0
    val rhoP  = fm.particleDensityLbFt3
    val Mf    = s.fuelMoisture1hrPct / 100.0
    val U     = s.windSpeedMph * 88.0
    if Mf >= Mx then return Behavior(0.0, 0.0, 0.0)

    val rhoB    = w0 / delta
    val beta    = rhoB / rhoP
    val betaOp  = 3.348 * pow(sigma, -0.8189)
    val rel     = beta / betaOp

    val A         = 133.0 * pow(sigma, -0.7913)
    val gammaMax  = pow(sigma, 1.5) / (495.0 + 0.0594 * pow(sigma, 1.5))
    val gamma     = gammaMax * pow(rel, A) * exp(A * (1.0 - rel))

    val wn   = w0 * (1.0 - ST)
    val rM   = min(Mf / Mx, 1.0)
    val etaM = 1.0 - 2.59 * rM + 5.11 * rM * rM - 3.52 * rM * rM * rM
    val etaS = 0.174 * pow(Se, -0.19)

    val IR = gamma * wn * h * etaM * etaS
    val xi = exp((0.792 + 0.681 * sqrt(sigma)) * (beta + 0.1)) / (192.0 + 0.2595 * sigma)

    val C = 7.47 * exp(-0.133 * pow(sigma, 0.55))
    val B = 0.02526 * pow(sigma, 0.54)
    val E = 0.715 * exp(-3.59e-4 * sigma)
    val phiW = C * pow(U, B) * pow(rel, -E)

    val eps = exp(-138.0 / sigma)
    val Qig = 250.0 + 1116.0 * Mf
    val R   = (IR * xi * (1.0 + phiW)) / (rhoB * eps * Qig)

    val tR  = 384.0 / sigma
    val IB  = IR * R * tR / 60.0
    val FL  = 0.45 * pow(IB, 0.46)

    Behavior(R, FL, IB)

  private def fmt(v: Double): String = f"$v%.4f"
EOF

cd /app && sbt --batch "run compute"
