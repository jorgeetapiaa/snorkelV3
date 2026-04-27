package com.harbor.fuel.model

final case class PlotSurvey(
  plotId: String,
  longitude: Double,
  latitude: Double,
  elevationM: Double,
  slopePct: Double,
  canopyCoverPct: Double,
  canopyHeightM: Double,
  canopyBaseHeightM: Double,
  shrubCoverPct: Double,
  shrubHeightM: Double,
  grassCoverPct: Double,
  grassHeightM: Double,
  litterDepthCm: Double,
  duffDepthCm: Double,
  cwd1hr: Long,
  cwd10hr: Long,
  cwd100hr: Long,
  cwd1000hr: Long,
)
