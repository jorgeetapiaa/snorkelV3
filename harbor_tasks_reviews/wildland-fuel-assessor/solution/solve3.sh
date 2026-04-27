#!/bin/bash
set -euo pipefail

cat > /app/src/main/scala/com/harbor/fuel/report/AssessmentReport.scala << 'EOF'
package com.harbor.fuel.report

import com.harbor.fuel.io.Hdf5Reader
import com.harbor.fuel.model.{PlotSurvey, Structure}
import java.io.PrintWriter
import java.nio.file.{Files, Paths}
import scala.io.Source
import scala.math.{atan2, cos, sin, sqrt, toRadians}

object AssessmentReport:
  private val EarthRadiusM      = 6371000.0
  private val FtPerMeter        = 0.3048
  private val FlameThresholdFt  = 4.0
  private val ThinModels        = Set("TU5", "TL3")
  private val BurnModels        = Set("GR1", "GR2", "SH2", "SH5")
  private val WorstScenario     = "97th_percentile"

  def writeReport(
    outPath: String,
    structuresJson: String,
    plotSurveysH5: String,
    fireBehaviorCsv: String,
  ): Unit =
    val structures = readStructures(structuresJson)
    val plots      = Hdf5Reader.readPlotSurveys(plotSurveysH5)
    val coords     = plots.map(p => p.plotId -> (p.longitude, p.latitude)).toMap
    val fb         = readFireBehavior(fireBehaviorCsv)
    val worstByPlot = fb.view
      .filter(_.scenario == WorstScenario)
      .map(row => row.plotId -> row)
      .toMap

    val entries = structures.map { s =>
      val covered = plots.filter { p =>
        haversineM(s.longitude, s.latitude, p.longitude, p.latitude) <= s.defensibleSpaceFt * FtPerMeter
      }
      val highRisk = covered.filter(p => worstByPlot.get(p.plotId).exists(_.flameLengthFt > FlameThresholdFt))
      val highRiskIds = highRisk.map(_.plotId).sorted
      val atRisk = highRiskIds.nonEmpty
      val dominant =
        if highRiskIds.isEmpty then ""
        else
          val counts = highRisk.groupBy(p => worstByPlot(p.plotId).fuelModel).view.mapValues(_.size).toMap
          val maxCount = counts.values.max
          counts.filter(_._2 == maxCount).keys.toSeq.sorted.head
      val prescription =
        if !atRisk then ""
        else if ThinModels.contains(dominant) then "mechanical_thinning"
        else if BurnModels.contains(dominant) then "prescribed_burn"
        else "mixed"
      StructureEntry(s.structureId, atRisk, highRiskIds, dominant, prescription)
    }

    val atRiskCount     = entries.count(_.atRisk)
    val totalHighRisk   = entries.map(_.highRiskPlotIds.size).sum
    val structuresJsonArr = ujson.Arr(entries.map { e =>
      ujson.Obj(
        "structure_id"          -> ujson.Str(e.structureId),
        "at_risk"               -> ujson.Bool(e.atRisk),
        "high_risk_plot_ids"    -> ujson.Arr(e.highRiskPlotIds.map(ujson.Str(_))*),
        "dominant_fuel_model"   -> ujson.Str(e.dominantFuelModel),
        "prescription"          -> ujson.Str(e.prescription),
      )
    }*)
    val doc = ujson.Obj(
      "structures" -> structuresJsonArr,
      "summary" -> ujson.Obj(
        "total_structures"       -> ujson.Num(entries.size),
        "at_risk_count"          -> ujson.Num(atRiskCount),
        "total_high_risk_plots"  -> ujson.Num(totalHighRisk),
      ),
    )
    Files.createDirectories(Paths.get(outPath).getParent)
    val out = new PrintWriter(outPath)
    try out.write(ujson.write(doc, indent = 2))
    finally out.close()

  private def readStructures(path: String): Seq[Structure] =
    val raw = ujson.read(Files.readString(Paths.get(path)))
    raw.arr.toSeq.map { o =>
      Structure(
        structureId       = o("structure_id").str,
        longitude         = o("longitude").num,
        latitude          = o("latitude").num,
        defensibleSpaceFt = o("defensible_space_ft").num,
      )
    }

  private final case class Row(plotId: String, scenario: String, fuelModel: String, flameLengthFt: Double)

  private def readFireBehavior(path: String): Seq[Row] =
    val src = Source.fromFile(path)
    try
      val lines = src.getLines().toVector
      lines.drop(1).map { line =>
        val cols = line.split(",", -1)
        Row(cols(0), cols(1), cols(2), cols(4).toDouble)
      }
    finally src.close()

  private final case class StructureEntry(
    structureId: String,
    atRisk: Boolean,
    highRiskPlotIds: Seq[String],
    dominantFuelModel: String,
    prescription: String,
  )

  private def haversineM(lon1: Double, lat1: Double, lon2: Double, lat2: Double): Double =
    val phi1 = toRadians(lat1)
    val phi2 = toRadians(lat2)
    val dphi = toRadians(lat2 - lat1)
    val dlam = toRadians(lon2 - lon1)
    val a = sin(dphi / 2) * sin(dphi / 2) + cos(phi1) * cos(phi2) * sin(dlam / 2) * sin(dlam / 2)
    val c = 2 * atan2(sqrt(a), sqrt(1 - a))
    EarthRadiusM * c
EOF

cd /app && sbt --batch "run report"
