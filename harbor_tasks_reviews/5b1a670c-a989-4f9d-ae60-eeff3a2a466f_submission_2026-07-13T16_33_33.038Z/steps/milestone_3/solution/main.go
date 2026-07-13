package main

import (
	"bufio"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
)

const gConst = 9.80665

type shiftRow struct {
	LoggedAt       string  `json:"logged_at"`
	RunID          string  `json:"run_id"`
	TracePath      string  `json:"trace_path"`
	BallisticSet    string  `json:"pendulum_set"`
	BearingPack    string  `json:"cable_pack"`
	HubMassKG      float64 `json:"bob_mass_kg"`
	WorkshopTempC  float64 `json:"chamber_pressure_kpa"`
	BulletinCode   string  `json:"bulletin_code"`
}

type decisionRow struct {
	RunID             string  `json:"run_id"`
	BallisticSet       string  `json:"pendulum_set"`
	BearingPack       string  `json:"cable_pack"`
	Status            string  `json:"status"`
	ExclusionCode     *string `json:"exclusion_code"`
	TrimPoints        int     `json:"trim_points"`
	CalibrationSource string  `json:"calibration_source"`
}

type runDecisionsDoc struct {
	ArchiveVersion string        `json:"archive_version"`
	GeneratedAt    string        `json:"generated_at"`
	RejectedNotes  []string      `json:"rejected_notes"`
	Decisions      []decisionRow `json:"decisions"`
}

type analysisRun struct {
	RunID                string  `json:"run_id"`
	MethodID             string  `json:"method_id"`
	EquilibriumOmegaRadS float64 `json:"peak_angle_rad"`
	MomentInertiaKgM2    float64 `json:"muzzle_energy_j"`
	PlateauPoints        int     `json:"plateau_points"`
	SnrRadS              float64 `json:"snr_rad"`
}

type analysisSummary struct {
	IncludedRuns int            `json:"included_runs"`
	ExcludedRuns int            `json:"excluded_runs"`
	MethodCounts map[string]int `json:"method_counts"`
}

type profileAnalysisDoc struct {
	GeneratedAt string          `json:"generated_at"`
	Runs        []analysisRun   `json:"runs"`
	Summary     analysisSummary `json:"summary"`
}

type trendBlock struct {
	HeavyDiskMeanInertia float64 `json:"heavy_bob_mean_energy"`
	LightRingMeanInertia float64 `json:"light_bob_mean_energy"`
	Direction            string  `json:"direction"`
}

type physicsConclusionDoc struct {
	GeneratedAt        string     `json:"generated_at"`
	HypothesisID       string     `json:"hypothesis_id"`
	SupportsHypothesis bool       `json:"supports_hypothesis"`
	OutlierRunIDs      []string   `json:"outlier_run_ids"`
	OutlierReason      *string    `json:"outlier_reason"`
	Trend              trendBlock `json:"trend"`
	Notes              []string   `json:"notes"`
}

var cableSag = map[string]map[string]float64{
	"shift_header": {
		"steel": 0.12,
		"nylon":  0.31,
	},
	"handbook_cable_sag_override": {
		"steel": 0.39,
		"nylon":  0.39,
	},
}

var humidityTable = map[float64]float64{
	21.5: 997.9,
	22.0: 997.8,
	22.5: 997.6,
	23.0: 997.4,
	24.0: 997.0,
}

func stretchMultiplier(pack string) float64 {
	if pack == "nylon" {
		return math.Cos(95.0 * math.Pi / 180.0)
	}
	return 1.0
}

func readFile(path string) (string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	return string(data), nil
}

func writeFile(path string, body string) error {
	return os.WriteFile(path, []byte(body), 0o644)
}

func readShiftLog(path string) ([]shiftRow, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	var rows []shiftRow
	scanner := bufio.NewScanner(file)
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" {
			continue
		}
		var row shiftRow
		if err := json.Unmarshal([]byte(line), &row); err != nil {
			return nil, err
		}
		rows = append(rows, row)
	}
	return rows, scanner.Err()
}

func newestGeneratedAt(rows []shiftRow) string {
	newest := ""
	for _, row := range rows {
		if row.LoggedAt > newest {
			newest = row.LoggedAt
		}
	}
	if len(newest) < 10 {
		panic("logged_at missing date")
	}
	return newest[:10] + "T00:00:00Z"
}

func extractSection(text, heading, nextHeading string) string {
	start := strings.Index(text, heading)
	if start < 0 {
		return ""
	}
	rest := text[start+len(heading):]
	end := strings.Index(rest, nextHeading)
	if end < 0 {
		return rest
	}
	return rest[:end]
}

func parseBacktickPair(line string) (string, string) {
	var parts []string
	for {
		start := strings.Index(line, "`")
		if start < 0 {
			break
		}
		rest := line[start+1:]
		end := strings.Index(rest, "`")
		if end < 0 {
			break
		}
		parts = append(parts, rest[:end])
		line = rest[end+1:]
	}
	if len(parts) >= 2 {
		return parts[0], parts[1]
	}
	return "", ""
}

func parseFirstBacktick(line string) string {
	start := strings.Index(line, "`")
	if start < 0 {
		return ""
	}
	rest := line[start+1:]
	end := strings.Index(rest, "`")
	if end < 0 {
		return ""
	}
	return rest[:end]
}

func loadExcludedCodes() map[string]bool {
	text, err := readFile("/workspace/docs/operator-corpus/volume-1-binding-policy.md")
	if err != nil {
		panic(err)
	}
	section := extractSection(text, "## Bulletin exclusions", "## Draft bulletin codes logged but not binding")
	codes := map[string]bool{}
	for _, line := range strings.Split(section, "\n") {
		field := parseFirstBacktick(line)
		if strings.HasPrefix(field, "BP-") {
			codes[field] = true
		}
	}
	return codes
}

func loadReinstatementTrims() map[string]int {
	text, err := readFile("/workspace/docs/operator-corpus/volume-2-scoped-exceptions.md")
	if err != nil {
		panic(err)
	}
	heading := "## Reinstatement rule"
	start := strings.Index(text, heading)
	if start < 0 {
		return map[string]int{}
	}
	section := text[start+len(heading):]
	trim := map[string]int{}
	for _, line := range strings.Split(section, "\n") {
		if !strings.Contains(line, "run-bp-") {
			continue
		}
		runID, value := parseBacktickPair(line)
		if strings.HasPrefix(runID, "run-bp-") && value != "" {
			n, _ := strconv.Atoi(value)
			trim[runID] = n
		}
	}
	return trim
}

func loadTrimTable() map[string]int {
	text, err := readFile("/workspace/docs/operator-corpus/volume-2-scoped-exceptions.md")
	if err != nil {
		panic(err)
	}
	section := extractSection(text, "## Trim points", "## Handbook cable sag override")
	trim := map[string]int{}
	for _, line := range strings.Split(section, "\n") {
		if !strings.Contains(line, "run-bp-") {
			continue
		}
		runID, value := parseBacktickPair(line)
		if strings.HasPrefix(runID, "run-bp-") && value != "" {
			n, _ := strconv.Atoi(value)
			trim[runID] = n
		}
	}
	for runID, value := range loadReinstatementTrims() {
		trim[runID] = value
	}
	return trim
}

func loadCalibrationTable() map[string]string {
	text, err := readFile("/workspace/docs/operator-corpus/volume-2-scoped-exceptions.md")
	if err != nil {
		panic(err)
	}
	section := extractSection(text, "## Handbook cable sag override", "## Reinstatement rule")
	cal := map[string]string{}
	for _, line := range strings.Split(section, "\n") {
		if !strings.Contains(line, "run-bp-") {
			continue
		}
		runID, value := parseBacktickPair(line)
		if strings.HasPrefix(runID, "run-bp-") && value != "" {
			cal[runID] = value
		}
	}
	return cal
}

func strPtr(value string) *string {
	return &value
}

func buildDecisions(rows []shiftRow) []decisionRow {
	trim := loadTrimTable()
	calibration := loadCalibrationTable()
	excludedCodes := loadExcludedCodes()
	sort.Slice(rows, func(i, j int) bool {
		return rows[i].RunID < rows[j].RunID
	})
	var decisions []decisionRow
	for _, row := range rows {
		if excludedCodes[row.BulletinCode] {
			code := row.BulletinCode
			decisions = append(decisions, decisionRow{
				RunID:             row.RunID,
				BallisticSet:       row.BallisticSet,
				BearingPack:       row.BearingPack,
				Status:            "excluded",
				ExclusionCode:     &code,
				TrimPoints:        0,
				CalibrationSource: "excluded",
			})
			continue
		}
		cal := "shift_header"
		if override, ok := calibration[row.RunID]; ok {
			cal = override
		}
		tp := 0
		if v, ok := trim[row.RunID]; ok {
			tp = v
		}
		decisions = append(decisions, decisionRow{
			RunID:             row.RunID,
			BallisticSet:       row.BallisticSet,
			BearingPack:       row.BearingPack,
			Status:            "included",
			ExclusionCode:     nil,
			TrimPoints:        tp,
			CalibrationSource: cal,
		})
	}
	return decisions
}

func marshalPretty(value any) (string, error) {
	data, err := json.MarshalIndent(value, "", "  ")
	if err != nil {
		return "", err
	}
	return string(data) + "\n", nil
}

func flagValue(args []string, name string) string {
	for i := 0; i < len(args)-1; i++ {
		if args[i] == name {
			return args[i+1]
		}
	}
	return ""
}

func checkSkipEnv(name string) {
	if os.Getenv(name) != "" {
		fmt.Fprintf(os.Stderr, "%s is set\n", name)
		os.Exit(1)
	}
}

func extractDecisions(args []string) {
	checkSkipEnv("BALLISTIC_LAB_SKIP_CORPUS")
	shiftPath := flagValue(args, "--shift-log")
	outPath := flagValue(args, "--out")
	if shiftPath == "" || outPath == "" {
		fmt.Fprintln(os.Stderr, "missing flags for extract-decisions")
		os.Exit(1)
	}
	rows, err := readShiftLog(shiftPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	doc := runDecisionsDoc{
		ArchiveVersion: "2025.03",
		GeneratedAt:    newestGeneratedAt(rows),
		RejectedNotes: []string{
			"volume-3-draft-bulletin-codes",
			"volume-3-legacy-trim-table",
		},
		Decisions: buildDecisions(rows),
	}
	body, err := marshalPretty(doc)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	if err := writeFile(outPath, body); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
}

func readProfile(path string) ([]float64, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	reader := csv.NewReader(file)
	records, err := reader.ReadAll()
	if err != nil {
		return nil, err
	}
	var omegas []float64
	for idx, row := range records {
		if idx == 0 {
			continue
		}
		if len(row) < 2 || row[1] == "" {
			continue
		}
		val, err := strconv.ParseFloat(row[1], 64)
		if err != nil {
			return nil, err
		}
		omegas = append(omegas, val)
	}
	return omegas, nil
}

func median(values []float64) float64 {
	if len(values) == 0 {
		return 0
	}
	cp := append([]float64(nil), values...)
	sort.Float64s(cp)
	mid := len(cp) / 2
	if len(cp)%2 == 0 {
		return (cp[mid-1] + cp[mid]) / 2.0
	}
	return cp[mid]
}

func plateauRange(omegas []float64) float64 {
	if len(omegas) < 15 {
		return 999
	}
	tail := omegas[len(omegas)-15:]
	minV := tail[0]
	maxV := tail[0]
	for _, v := range tail {
		if v < minV {
			minV = v
		}
		if v > maxV {
			maxV = v
		}
	}
	return maxV - minV
}

func estimateSnr(omegas []float64) float64 {
	if len(omegas) == 0 {
		return 0
	}
	floor := median(omegas[:minInt(20, len(omegas))])
	maxV := omegas[0]
	for _, v := range omegas {
		if v > maxV {
			maxV = v
		}
	}
	return maxV - floor
}

func minInt(a, b int) int {
	if a < b {
		return a
	}
	return b
}

func round3(v float64) float64 {
	return math.Round(v*1000) / 1000
}

func round4(v float64) float64 {
	return math.Round(v*10000) / 10000
}

func round2(v float64) float64 {
	return math.Round(v*100) / 100
}

func humidityForTemp(temp float64) float64 {
	if v, ok := humidityTable[temp]; ok {
		return v
	}
	keys := make([]float64, 0, len(humidityTable))
	for k := range humidityTable {
		keys = append(keys, k)
	}
	sort.Float64s(keys)
	if temp < keys[0] {
		lo, hi := keys[0], keys[1]
		frac := (temp - lo) / (hi - lo)
		return humidityTable[lo] + frac*(humidityTable[hi]-humidityTable[lo])
	}
	if temp > keys[len(keys)-1] {
		lo, hi := keys[len(keys)-2], keys[len(keys)-1]
		frac := (temp - lo) / (hi - lo)
		return humidityTable[lo] + frac*(humidityTable[hi]-humidityTable[lo])
	}
	for i := 0; i < len(keys)-1; i++ {
		lo := keys[i]
		hi := keys[i+1]
		if temp >= lo && temp <= hi {
			frac := (temp - lo) / (hi - lo)
			return humidityTable[lo] + frac*(humidityTable[hi]-humidityTable[lo])
		}
	}
	return humidityTable[keys[len(keys)-1]]
}

func cableSagRadS(calibration, pack string) float64 {
	return cableSag[calibration][pack]
}

func analyzeOneProfile(trace string, trim int, pack string, hubKG, temp float64, calibration string) analysisRun {
	omegas, err := readProfile(trace)
	if err != nil {
		panic(err)
	}
	if trim > 0 && trim < len(omegas) {
		omegas = omegas[trim:]
	}
	snr := estimateSnr(omegas)
	tailLen := 15
	if len(omegas) < tailLen {
		tailLen = len(omegas)
	}
	tail := omegas[len(omegas)-tailLen:]
	plateau := plateauRange(omegas)

	method := "swing_only"
	if calibration == "handbook_cable_sag_override" {
		method = "handbook_cable_sag_override"
	} else if snr < 2.35 {
		method = "edge_peak"
	} else if len(omegas) >= 15 && plateau < 0.28 {
		method = "ballistic_fit"
	}

	eq := median(tail)
	if method == "edge_peak" {
		eq = 0
		for _, v := range omegas {
			if v > eq {
				eq = v
			}
		}
	}

	offset := cableSagRadS(calibration, pack)
	effective := eq - offset
	if pack == "steel" && temp < 22.0 {
		effective *= 1.04
	}
	humidity := humidityForTemp(temp)
	mu := stretchMultiplier(pack)
	inertia := 0.0
	if effective > 0 && mu != 0 {
		inertia = effective * humidity * gConst * hubKG / (1750.0 * mu)
	}

	return analysisRun{
		MethodID:             method,
		EquilibriumOmegaRadS: round3(eq),
		MomentInertiaKgM2:    round4(inertia),
		PlateauPoints:        len(tail),
		SnrRadS:              round2(snr),
	}
}

func analyzeProfiles(args []string) {
	checkSkipEnv("BALLISTIC_LAB_SKIP_ANALYSIS")
	decisionsPath := flagValue(args, "--decisions")
	shiftPath := flagValue(args, "--shift-log")
	outPath := flagValue(args, "--out")
	if decisionsPath == "" || shiftPath == "" || outPath == "" {
		fmt.Fprintln(os.Stderr, "missing flags for analyze-profiles")
		os.Exit(1)
	}
	decBody, err := readFile(decisionsPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	var decisionsDoc runDecisionsDoc
	if err := json.Unmarshal([]byte(decBody), &decisionsDoc); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	shiftRows, err := readShiftLog(shiftPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	shiftMap := map[string]shiftRow{}
	for _, row := range shiftRows {
		shiftMap[row.RunID] = row
	}

	var runs []analysisRun
	methodCounts := map[string]int{}
	excluded := 0
	for _, decision := range decisionsDoc.Decisions {
		if decision.Status == "excluded" {
			excluded++
			continue
		}
		shift := shiftMap[decision.RunID]
		metrics := analyzeOneProfile(
			shift.TracePath,
			decision.TrimPoints,
			decision.BearingPack,
			shift.HubMassKG,
			shift.WorkshopTempC,
			decision.CalibrationSource,
		)
		metrics.RunID = decision.RunID
		methodCounts[metrics.MethodID]++
		runs = append(runs, metrics)
	}
	sort.Slice(runs, func(i, j int) bool {
		return runs[i].RunID < runs[j].RunID
	})

	keys := make([]string, 0, len(methodCounts))
	for k := range methodCounts {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	sortedCounts := map[string]int{}
	for _, k := range keys {
		sortedCounts[k] = methodCounts[k]
	}

	doc := profileAnalysisDoc{
		GeneratedAt: decisionsDoc.GeneratedAt,
		Runs:        runs,
		Summary: analysisSummary{
			IncludedRuns: len(runs),
			ExcludedRuns: excluded,
			MethodCounts: sortedCounts,
		},
	}
	body, err := marshalPretty(doc)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	if err := writeFile(outPath, body); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
}

func uniqueSorted(items []string) []string {
	seen := map[string]bool{}
	var out []string
	for _, item := range items {
		if seen[item] {
			continue
		}
		seen[item] = true
		out = append(out, item)
	}
	sort.Strings(out)
	return out
}

func validateTrends(args []string) {
	checkSkipEnv("BALLISTIC_LAB_SKIP_VALIDATION")
	decisionsPath := flagValue(args, "--decisions")
	analysisPath := flagValue(args, "--analysis")
	outPath := flagValue(args, "--out")
	if decisionsPath == "" || analysisPath == "" || outPath == "" {
		fmt.Fprintln(os.Stderr, "missing flags for validate-trends")
		os.Exit(1)
	}
	decBody, err := readFile(decisionsPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	var decisionsDoc runDecisionsDoc
	if err := json.Unmarshal([]byte(decBody), &decisionsDoc); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	analysisBody, err := readFile(analysisPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	var analysisDoc profileAnalysisDoc
	if err := json.Unmarshal([]byte(analysisBody), &analysisDoc); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}

	decisionMap := map[string]decisionRow{}
	for _, row := range decisionsDoc.Decisions {
		decisionMap[row.RunID] = row
	}

	var heavyMeans []float64
	var lightMeans []float64
	var outliers []string
	for _, run := range analysisDoc.Runs {
		decision := decisionMap[run.RunID]
		if decision.BallisticSet == "heavy_bob" {
			heavyMeans = append(heavyMeans, run.MomentInertiaKgM2)
		} else {
			lightMeans = append(lightMeans, run.MomentInertiaKgM2)
		}
		if decision.BallisticSet == "heavy_bob" && run.MethodID != "ballistic_fit" {
			outliers = append(outliers, run.RunID)
		}
	}

	heavyMean := 0.0
	if len(heavyMeans) > 0 {
		sum := 0.0
		for _, v := range heavyMeans {
			sum += v
		}
		heavyMean = round4(sum / float64(len(heavyMeans)))
	}
	lightMean := 0.0
	if len(lightMeans) > 0 {
		sum := 0.0
		for _, v := range lightMeans {
			sum += v
		}
		lightMean = round4(sum / float64(len(lightMeans)))
	}

	gap := lightMean - heavyMean
	direction := "flat"
	if gap > 0.0025 {
		direction = "light_bob_higher"
	} else if heavyMean-lightMean > 0.0025 {
		direction = "heavy_bob_higher"
	}

	supports := true
	for _, run := range analysisDoc.Runs {
		decision := decisionMap[run.RunID]
		if decision.BallisticSet != "heavy_bob" {
			continue
		}
		if run.MethodID != "ballistic_fit" {
			supports = false
			break
		}
		if math.Abs(run.MomentInertiaKgM2-heavyMean) > 0.0035 {
			supports = false
			break
		}
	}

	var notes []string
	if len(outliers) > 0 {
		notes = append(notes, "method_outlier_present")
	}
	for _, run := range analysisDoc.Runs {
		decision := decisionMap[run.RunID]
		if decision.BallisticSet == "light_bob" && run.MomentInertiaKgM2 < 0 {
			notes = append(notes, "light_bob_negative_energy")
			break
		}
	}
	if !supports {
		spread := false
		for _, run := range analysisDoc.Runs {
			decision := decisionMap[run.RunID]
			if decision.BallisticSet != "heavy_bob" {
				continue
			}
			if math.Abs(run.MomentInertiaKgM2-heavyMean) > 0.0035 {
				spread = true
				break
			}
		}
		if spread {
			notes = append(notes, "heavy_energy_spread_exceeded")
		}
	}
	notes = uniqueSorted(notes)
	sort.Strings(outliers)

	var outlierReason *string
	if len(outliers) > 0 {
		outlierReason = strPtr("non_ballistic_fit_method")
	}

	doc := physicsConclusionDoc{
		GeneratedAt:        decisionsDoc.GeneratedAt,
		HypothesisID:       "H-bp-uniform-energy",
		SupportsHypothesis: supports,
		OutlierRunIDs:      outliers,
		OutlierReason:      outlierReason,
		Trend: trendBlock{
			HeavyDiskMeanInertia: heavyMean,
			LightRingMeanInertia: lightMean,
			Direction:            direction,
		},
		Notes: notes,
	}
	body, err := marshalPretty(doc)
	if err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
	if err := writeFile(outPath, body); err != nil {
		fmt.Fprintln(os.Stderr, err.Error())
		os.Exit(1)
	}
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: ballistic-lab <subcommand>")
		os.Exit(1)
	}
	cmd := os.Args[1]
	args := os.Args[2:]
	switch cmd {
	case "extract-decisions":
		extractDecisions(args)
	case "analyze-profiles":
		analyzeProfiles(args)
	case "validate-trends":
		validateTrends(args)
	default:
		fmt.Fprintf(os.Stderr, "unknown subcommand %s\n", cmd)
		os.Exit(1)
	}
}
