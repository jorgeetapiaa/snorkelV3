import std/[os, osproc, strformat, strutils, sequtils, json, math, algorithm, tables]

const
  DB_PATH = "/app/drainage.db"
  DATA_DIR = "/app/data"
  OUT_DIR = "/app/out"
  GAMMA_W = 9.81
  G_ACC = 9.81
  PI_F = 3.141592653589793

proc runIj(sql: string): int =
  writeFile("/tmp/_drainage.sql", sql)
  let res = execCmdEx("ij /tmp/_drainage.sql 2>&1")
  if res.exitCode != 0:
    stderr.writeLine(res.output)
  res.exitCode

proc readCsvRows(path: string): seq[seq[string]] =
  if not fileExists(path): return @[]
  var first = true
  for line in lines(path):
    if first:
      first = false
      continue
    let s = line.strip()
    if s.len == 0: continue
    result.add(s.split(',').mapIt(it.strip()))

proc sqlVal(s: string): string =
  if s.len == 0: return "NULL"
  try:
    discard parseFloat(s)
    return s
  except ValueError:
    discard
  "'" & s.replace("'", "''") & "'"

proc multiRowInsert(table: string, rows: seq[seq[string]]): string =
  if rows.len == 0: return ""
  var tuples: seq[string]
  for row in rows:
    let vals = row.mapIt(sqlVal(it)).join(", ")
    tuples.add("  (" & vals & ")")
  "INSERT INTO " & table & " VALUES\n" & tuples.join(",\n") & ";\n"

proc cmdLoad() =
  removeDir(DB_PATH)
  var script = "CONNECT 'jdbc:derby:" & DB_PATH & ";create=true';\n"
  script.add("AUTOCOMMIT OFF;\n")
  script.add("""CREATE TABLE walls(
  wall_id VARCHAR(32) PRIMARY KEY,
  wall_type VARCHAR(32) NOT NULL,
  height_m DOUBLE NOT NULL,
  wall_length_m DOUBLE NOT NULL,
  stem_thickness_m DOUBLE NOT NULL,
  base_width_m DOUBLE NOT NULL,
  backfill_width_m DOUBLE NOT NULL,
  critical_height_m DOUBLE NOT NULL
);
CREATE TABLE backfill_soils(
  wall_id VARCHAR(32) PRIMARY KEY,
  k_sat_m_per_s DOUBLE NOT NULL,
  specific_yield DOUBLE NOT NULL,
  unit_weight_kn_per_m3 DOUBLE NOT NULL
);
CREATE TABLE drainage_aggregates(
  wall_id VARCHAR(32) PRIMARY KEY,
  thickness_m DOUBLE NOT NULL,
  k_agg_m_per_s DOUBLE NOT NULL
);
CREATE TABLE pipe_drains(
  wall_id VARCHAR(32) PRIMARY KEY,
  diameter_m DOUBLE NOT NULL,
  slope DOUBLE NOT NULL,
  manning_n DOUBLE NOT NULL
);
CREATE TABLE weep_holes(
  wall_id VARCHAR(32) PRIMARY KEY,
  spacing_m DOUBLE NOT NULL,
  diameter_m DOUBLE NOT NULL,
  discharge_coeff DOUBLE NOT NULL
);
CREATE TABLE design_storms(
  wall_id VARCHAR(32) NOT NULL,
  time_hr DOUBLE NOT NULL,
  intensity_mm_per_hr DOUBLE NOT NULL,
  PRIMARY KEY (wall_id, time_hr)
);
""")
  let tables = [
    ("walls.csv", "walls"),
    ("backfill_soils.csv", "backfill_soils"),
    ("drainage_aggregates.csv", "drainage_aggregates"),
    ("pipe_drains.csv", "pipe_drains"),
    ("weep_holes.csv", "weep_holes"),
  ]
  for (fname, table) in tables:
    let rows = readCsvRows(DATA_DIR / fname)
    script.add(multiRowInsert(table, rows))
  var stormFiles: seq[string]
  for fpath in walkFiles(DATA_DIR / "design_storms" / "*.csv"):
    stormFiles.add(fpath)
  stormFiles.sort()
  var allStorm: seq[seq[string]]
  for fpath in stormFiles:
    for row in readCsvRows(fpath):
      allStorm.add(row)
  script.add(multiRowInsert("design_storms", allStorm))
  script.add("COMMIT;\nDISCONNECT;\nEXIT;\n")
  if runIj(script) != 0: quit(1)

type
  WallConfig = object
    wall_id: string
    wall_type: string
    height_m, wall_length_m: float
    stem_thickness_m, base_width_m: float
    backfill_width_m, critical_height_m: float
    k_sat_m_per_s, specific_yield, unit_weight_kn_per_m3: float
    agg_thickness_m, k_agg_m_per_s: float
    pipe_diameter_m, pipe_slope, manning_n: float
    weep_spacing_m, weep_diameter_m, weep_cd: float

  StormPoint = tuple[t_hr, i_mmph: float]

proc parseExportCsv(path: string): seq[seq[string]] =
  if not fileExists(path): return @[]
  for line in lines(path):
    let s = line.strip()
    if s.len == 0: continue
    result.add(s.split(',').mapIt(it.strip().strip(chars = {'"'})))

proc rowToWall(r: seq[string]): WallConfig =
  result.wall_id = r[0]
  result.wall_type = r[1]
  result.height_m = parseFloat(r[2])
  result.wall_length_m = parseFloat(r[3])
  result.stem_thickness_m = parseFloat(r[4])
  result.base_width_m = parseFloat(r[5])
  result.backfill_width_m = parseFloat(r[6])
  result.critical_height_m = parseFloat(r[7])
  result.k_sat_m_per_s = parseFloat(r[8])
  result.specific_yield = parseFloat(r[9])
  result.unit_weight_kn_per_m3 = parseFloat(r[10])
  result.agg_thickness_m = parseFloat(r[11])
  result.k_agg_m_per_s = parseFloat(r[12])
  result.pipe_diameter_m = parseFloat(r[13])
  result.pipe_slope = parseFloat(r[14])
  result.manning_n = parseFloat(r[15])
  result.weep_spacing_m = parseFloat(r[16])
  result.weep_diameter_m = parseFloat(r[17])
  result.weep_cd = parseFloat(r[18])

const WALL_COLS = "w.wall_id, w.wall_type, w.height_m, w.wall_length_m, w.stem_thickness_m, " &
                  "w.base_width_m, w.backfill_width_m, w.critical_height_m, b.k_sat_m_per_s, " &
                  "b.specific_yield, b.unit_weight_kn_per_m3, a.thickness_m, a.k_agg_m_per_s, " &
                  "p.diameter_m, p.slope, p.manning_n, wh.spacing_m, wh.diameter_m, wh.discharge_coeff"
const WALL_FROM = "FROM walls w " &
                  "JOIN backfill_soils b ON w.wall_id=b.wall_id " &
                  "JOIN drainage_aggregates a ON w.wall_id=a.wall_id " &
                  "JOIN pipe_drains p ON w.wall_id=p.wall_id " &
                  "JOIN weep_holes wh ON w.wall_id=wh.wall_id"

proc dualExport(sql1, out1, sql2, out2: string) =
  removeFile(out1)
  removeFile(out2)
  let e1 = sql1.replace("'", "''")
  let e2 = sql2.replace("'", "''")
  let script = "CONNECT 'jdbc:derby:" & DB_PATH & "';\n" &
               "CALL SYSCS_UTIL.SYSCS_EXPORT_QUERY('" & e1 & "', '" & out1 & "', ',', NULL, NULL);\n" &
               "CALL SYSCS_UTIL.SYSCS_EXPORT_QUERY('" & e2 & "', '" & out2 & "', ',', NULL, NULL);\n" &
               "DISCONNECT;\nEXIT;\n"
  discard runIj(script)

proc fetchWallAndStorm(wallId: string): (WallConfig, seq[StormPoint]) =
  let wallPath = "/tmp/_wall.csv"
  let stormPath = "/tmp/_storm.csv"
  let esc = wallId.replace("'", "''")
  let wallSql = "SELECT " & WALL_COLS & " " & WALL_FROM & " WHERE w.wall_id='" & esc & "'"
  let stormSql = "SELECT time_hr, intensity_mm_per_hr FROM design_storms WHERE wall_id='" &
                 esc & "' ORDER BY time_hr"
  dualExport(wallSql, wallPath, stormSql, stormPath)
  let rows = parseExportCsv(wallPath)
  if rows.len == 0:
    stderr.writeLine("Wall not found: " & wallId)
    quit(1)
  let w = rowToWall(rows[0])
  var storm: seq[StormPoint]
  for r in parseExportCsv(stormPath):
    storm.add((parseFloat(r[0]), parseFloat(r[1])))
  return (w, storm)

proc fetchAllWallsAndStorms(): (OrderedTable[string, WallConfig], Table[string, seq[StormPoint]]) =
  let wallPath = "/tmp/_walls_all.csv"
  let stormPath = "/tmp/_storms_all.csv"
  let wallSql = "SELECT " & WALL_COLS & " " & WALL_FROM & " ORDER BY w.wall_id"
  let stormSql = "SELECT wall_id, time_hr, intensity_mm_per_hr FROM design_storms ORDER BY wall_id, time_hr"
  dualExport(wallSql, wallPath, stormSql, stormPath)
  var walls: OrderedTable[string, WallConfig]
  for r in parseExportCsv(wallPath):
    let wc = rowToWall(r)
    walls[wc.wall_id] = wc
  var storms: Table[string, seq[StormPoint]]
  for r in parseExportCsv(stormPath):
    let id = r[0]
    if id notin storms: storms[id] = @[]
    storms[id].add((parseFloat(r[1]), parseFloat(r[2])))
  return (walls, storms)

proc interpStorm(storm: seq[StormPoint], t_hr: float): float =
  if storm.len == 0: return 0.0
  if t_hr <= storm[0].t_hr: return storm[0].i_mmph
  if t_hr >= storm[^1].t_hr: return storm[^1].i_mmph
  for k in 1 ..< storm.len:
    if t_hr <= storm[k].t_hr:
      let frac = (t_hr - storm[k-1].t_hr) / (storm[k].t_hr - storm[k-1].t_hr)
      return storm[k-1].i_mmph + frac * (storm[k].i_mmph - storm[k-1].i_mmph)
  storm[^1].i_mmph

proc simulatePeakHead(w: WallConfig, storm: seq[StormPoint]): float =
  const N = 60
  let L = w.backfill_width_m
  let dx = L / float(N - 1)
  let hBar = w.height_m / 2.0
  let D = w.k_sat_m_per_s * hBar / w.specific_yield
  if D <= 0.0: return 0.0
  let stormEndS = (if storm.len > 0: storm[^1].t_hr else: 0.0) * 3600.0
  if stormEndS <= 0.0: return 0.0
  let dtStab = 0.45 * dx * dx / D
  let dt = min(dtStab, stormEndS / 400.0)
  var h = newSeq[float](N)
  var hNew = newSeq[float](N)
  var hMax = 0.0
  var t = 0.0
  while t < stormEndS:
    let tHr = t / 3600.0
    let iMs = interpStorm(storm, tHr) / 1000.0 / 3600.0
    for j in 1 .. N - 2:
      hNew[j] = h[j] + dt * (D * (h[j-1] - 2.0 * h[j] + h[j+1]) / (dx * dx) + iMs / w.specific_yield)
    hNew[N-1] = 0.0
    hNew[0] = hNew[1]
    for j in 0 ..< N:
      h[j] = hNew[j]
      if h[j] > hMax: hMax = h[j]
    t += dt
  hMax

proc computeAndWrite(w: WallConfig, storm: seq[StormPoint]) =
  let undrainedForce = 0.5 * GAMMA_W * w.height_m * w.height_m
  let peakHead = simulatePeakHead(w, storm)
  let drainedForce = 0.5 * GAMMA_W * peakHead * peakHead
  let benefit =
    if undrainedForce > 0.0: (undrainedForce - drainedForce) / undrainedForce
    else: 0.0
  let pipeArea = PI_F * (w.pipe_diameter_m / 2.0) * (w.pipe_diameter_m / 2.0)
  let pipeR = w.pipe_diameter_m / 4.0
  let qPipe = (1.0 / w.manning_n) * pipeArea * pow(pipeR, 2.0 / 3.0) * sqrt(w.pipe_slope)
  let nWeeps = w.wall_length_m / w.weep_spacing_m
  let weepArea = PI_F * (w.weep_diameter_m / 2.0) * (w.weep_diameter_m / 2.0)
  let qPerWeep =
    if peakHead > 0.0: w.weep_cd * weepArea * sqrt(2.0 * G_ACC * peakHead)
    else: 0.0
  let qWeep = nWeeps * qPerWeep
  let qAgg = w.k_agg_m_per_s * w.agg_thickness_m * w.pipe_slope * w.wall_length_m
  let drainCap = qPipe + qWeep + qAgg
  var iPeakMm = 0.0
  for p in storm:
    if p.i_mmph > iPeakMm: iPeakMm = p.i_mmph
  let peakInflow = (iPeakMm / 1000.0 / 3600.0) * w.backfill_width_m * w.wall_length_m
  let isAdequate = peakHead <= w.critical_height_m and drainCap >= peakInflow
  let payload = %* {
    "wall_id": w.wall_id,
    "undrained_max_force_kn_per_m": undrainedForce,
    "peak_phreatic_height_m": peakHead,
    "drained_max_force_kn_per_m": drainedForce,
    "drain_capacity_m3_per_s": drainCap,
    "peak_inflow_m3_per_s": peakInflow,
    "benefit_ratio": benefit,
    "is_adequate": isAdequate
  }
  writeFile(OUT_DIR / ("seepage_" & w.wall_id & ".json"), $payload)

proc cmdAnalyze(wallId: string) =
  createDir(OUT_DIR)
  if wallId.len == 0:
    let (walls, storms) = fetchAllWallsAndStorms()
    for id, w in walls:
      let storm = if id in storms: storms[id] else: @[]
      computeAndWrite(w, storm)
  else:
    let (w, storm) = fetchWallAndStorm(wallId)
    computeAndWrite(w, storm)

proc cmdReport() =
  createDir(OUT_DIR)
  var paths: seq[string]
  for fpath in walkFiles(OUT_DIR / "seepage_*.json"):
    paths.add(fpath)
  paths.sort()
  var entries: seq[JsonNode]
  var adequate = 0
  var inadequate = 0
  for fpath in paths:
    let j = parseJson(readFile(fpath))
    let isAdequate = j["is_adequate"].getBool()
    var recs = newJArray()
    if not isAdequate:
      recs.add(newJString("increase_aggregate_thickness"))
      recs.add(newJString("add_weep_holes"))
      recs.add(newJString("upsize_pipe_diameter"))
      inc inadequate
    else:
      inc adequate
    let entry = %* {
      "wall_id": j["wall_id"].getStr(),
      "is_adequate": isAdequate,
      "benefit_ratio": j["benefit_ratio"].getFloat(),
      "peak_phreatic_height_m": j["peak_phreatic_height_m"].getFloat(),
      "recommendations": recs
    }
    entries.add(entry)
  let report = %* {
    "adequate_count": adequate,
    "inadequate_count": inadequate,
    "entries": entries
  }
  writeFile(OUT_DIR / "drainage_report.json", $report)

proc main() =
  if paramCount() < 1:
    stderr.writeLine("Usage: drainage-cli {load|analyze [--wall ID]|report}")
    quit(1)
  case paramStr(1)
  of "load":
    cmdLoad()
  of "analyze":
    var wallId = ""
    var i = 2
    while i <= paramCount():
      if paramStr(i) == "--wall" and i + 1 <= paramCount():
        wallId = paramStr(i + 1)
        break
      inc i
    cmdAnalyze(wallId)
  of "report":
    cmdReport()
  else:
    stderr.writeLine("Unknown command: " & paramStr(1))
    quit(1)

when isMainModule:
  main()
