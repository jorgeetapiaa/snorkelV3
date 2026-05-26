package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"sort"
)

type Zone struct {
	ZoneID            string  `json:"zone_id"`
	District          string  `json:"district"`
	PressureClass     string  `json:"pressure_class"`
	HydraulicCorridor string  `json:"hydraulic_corridor"`
	DemandM3          float64 `json:"demand_m3"`
	Criticality       int     `json:"criticality"`
	SpikeRisk         float64 `json:"spike_risk"`
	Mandatory         bool    `json:"mandatory"`
	EarliestWindow    int     `json:"earliest_window"`
	LatestWindow      int     `json:"latest_window"`
	SourceChlorine    float64 `json:"source_chlorine_mg_l"`
	TravelDecay       float64 `json:"travel_decay_mg_l"`
	MinResidual       float64 `json:"min_residual_mg_l"`
	RawTurbidity      float64 `json:"raw_turbidity_ntu"`
	MaxTurbidity      float64 `json:"max_turbidity_ntu"`
}

type Tank struct {
	TankID            string  `json:"tank_id"`
	District          string  `json:"district"`
	PressureClass     string  `json:"pressure_class"`
	AvailableVolumeM3 float64 `json:"available_volume_m3"`
	StartingVolumeM3  float64 `json:"starting_volume_m3"`
	MinimumReserveM3  float64 `json:"minimum_reserve_m3"`
}

type Pump struct {
	PumpID        string  `json:"pump_id"`
	TankID        string  `json:"tank_id"`
	PressureClass string  `json:"pressure_class"`
	MaxFlowM3H    float64 `json:"max_flow_m3h"`
	KwPerM3       float64 `json:"kw_per_m3"`
}

type Window struct {
	Window         int     `json:"window"`
	DurationH      float64 `json:"duration_h"`
	EnergyCapKwh   float64 `json:"energy_cap_kwh"`
	ChlorineCapKg  float64 `json:"chlorine_cap_kg"`
	CoagulantCapKg float64 `json:"coagulant_cap_kg"`
	Tariff         float64 `json:"tariff"`
}

type WindowsFile struct {
	Windows []Window `json:"windows"`
}

type DistrictQuota struct {
	MinShare float64 `json:"min_share"`
	MaxShare float64 `json:"max_share"`
}

type DistrictQuotasFile struct {
	Districts map[string]DistrictQuota `json:"districts"`
}

type Config struct {
	ChlorineDoseRange         []float64 `json:"chlorine_dose_range_mg_l"`
	CoagulantDoseRange        []float64 `json:"coagulant_dose_range_mg_l"`
	ChlorineResidualFactor    float64   `json:"chlorine_residual_factor"`
	CoagulantTurbidityFactor  float64   `json:"coagulant_turbidity_factor"`
	FlowDecayPerM3            float64   `json:"flow_decay_per_m3"`
	MaxResidualMgL            float64   `json:"max_residual_mg_l"`
	CorridorWindowFlowCapM3   float64   `json:"corridor_window_flow_cap_m3"`
	MaxBoostPerCorridorWindow int       `json:"max_boost_per_corridor_window"`
	TargetServedFraction      float64   `json:"target_served_fraction"`
	TargetWeightedFraction    float64   `json:"target_weighted_fraction"`
	TargetBoostShare          float64   `json:"target_boost_share"`
	TargetBufferShare         float64   `json:"target_buffer_share"`
	MinAssigned               int       `json:"min_assigned"`
}

type PlanRow struct {
	ZoneID           string  `json:"zone_id"`
	TankID           string  `json:"tank_id"`
	PumpID           string  `json:"pump_id"`
	Window           int     `json:"window"`
	FlowM3           float64 `json:"flow_m3"`
	ChlorineDoseMgL  float64 `json:"chlorine_dose_mg_l"`
	CoagulantDoseMgL float64 `json:"coagulant_dose_mg_l"`
	PriorityRank     int     `json:"priority_rank"`
	TreatmentMode    string  `json:"treatment_mode"`
}

type Summary struct {
	AssignedCount    int            `json:"assigned_count"`
	WindowCounts     map[string]int `json:"window_counts"`
	DistrictCounts   map[string]int `json:"district_counts"`
	TankCounts       map[string]int `json:"tank_counts"`
	ModeCounts       map[string]int `json:"mode_counts"`
	TotalFlowM3      float64        `json:"total_flow_m3"`
	TotalEnergyKwh   float64        `json:"total_energy_kwh"`
	TotalChlorineKg  float64        `json:"total_chlorine_kg"`
	TotalCoagulantKg float64        `json:"total_coagulant_kg"`
}

func readJSONL[T any](path string) []T {
	f, err := os.Open(path)
	if err != nil {
		panic(err)
	}
	defer f.Close()
	scanner := bufio.NewScanner(f)
	scanner.Buffer(make([]byte, 1024*1024), 8*1024*1024)
	var rows []T
	for scanner.Scan() {
		if len(scanner.Bytes()) == 0 {
			continue
		}
		var row T
		if err := json.Unmarshal(scanner.Bytes(), &row); err != nil {
			panic(err)
		}
		rows = append(rows, row)
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	return rows
}

func readJSON[T any](path string) T {
	data, err := os.ReadFile(path)
	if err != nil {
		panic(err)
	}
	var out T
	if err := json.Unmarshal(data, &out); err != nil {
		panic(err)
	}
	return out
}

func round6(v float64) float64 {
	return math.Round(v*1000000) / 1000000
}

func chemKg(dose, flow float64) float64 {
	return dose * flow / 1000.0
}

func sortedDistricts(quotas map[string]DistrictQuota) []string {
	keys := make([]string, 0, len(quotas))
	for key := range quotas {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	return keys
}

func doseForZone(z Zone, cfg Config) (float64, float64, bool) {
	chlorineBump := 0.10 + 0.016*z.SpikeRisk + 0.08*float64(z.Criticality)
	chlorine := (z.MinResidual+z.TravelDecay+z.DemandM3*cfg.FlowDecayPerM3-z.SourceChlorine)/cfg.ChlorineResidualFactor + chlorineBump
	coagulant := (z.RawTurbidity-z.MaxTurbidity)/cfg.CoagulantTurbidityFactor + 0.78
	if chlorine < cfg.ChlorineDoseRange[0] {
		chlorine = cfg.ChlorineDoseRange[0]
	}
	if coagulant < cfg.CoagulantDoseRange[0] {
		coagulant = cfg.CoagulantDoseRange[0]
	}
	if chlorine > cfg.ChlorineDoseRange[1] || coagulant > cfg.CoagulantDoseRange[1] {
		return 0, 0, false
	}
	return round6(chlorine), round6(coagulant), true
}

func modeForZone(z Zone) string {
	riskScore := z.SpikeRisk + float64(z.Criticality-6)*3.5 + (z.RawTurbidity-4.2)*4.0
	if riskScore >= 83.0 {
		return "BOOST"
	}
	if riskScore >= 61.0 || z.LatestWindow-z.EarliestWindow <= 2 || z.SourceChlorine < 0.25 || z.TravelDecay > 0.52 {
		return "BUFFER"
	}
	return "NORMAL"
}

func main() {
	inputDir := "/app/task_file/input_data"
	outputDir := "/app/task_file/output_data"
	if len(os.Args) >= 3 {
		inputDir = os.Args[1]
		outputDir = os.Args[2]
	}
	if err := os.MkdirAll(outputDir, 0755); err != nil {
		panic(err)
	}

	zones := readJSONL[Zone](inputDir + "/zones.jsonl")
	tanks := readJSONL[Tank](inputDir + "/tanks.jsonl")
	pumps := readJSONL[Pump](inputDir + "/pumps.jsonl")
	windowsFile := readJSON[WindowsFile](inputDir + "/windows.json")
	quotasFile := readJSON[DistrictQuotasFile](inputDir + "/district_quotas.json")
	cfg := readJSON[Config](inputDir + "/plant_config.json")

	tankByID := map[string]Tank{}
	for _, tank := range tanks {
		tankByID[tank.TankID] = tank
	}
	pumpByID := map[string]Pump{}
	for _, pump := range pumps {
		pumpByID[pump.PumpID] = pump
	}
	windowByID := map[int]Window{}
	for _, win := range windowsFile.Windows {
		windowByID[win.Window] = win
	}

	sort.Slice(zones, func(i, j int) bool {
		a, b := zones[i], zones[j]
		if a.Mandatory != b.Mandatory {
			return a.Mandatory
		}
		as := float64(a.Criticality)*1000 + a.SpikeRisk*4 - a.DemandM3*0.08
		bs := float64(b.Criticality)*1000 + b.SpikeRisk*4 - b.DemandM3*0.08
		if math.Abs(as-bs) > 1e-9 {
			return as > bs
		}
		return a.ZoneID < b.ZoneID
	})
	sort.Slice(pumps, func(i, j int) bool {
		if pumps[i].KwPerM3 != pumps[j].KwPerM3 {
			return pumps[i].KwPerM3 < pumps[j].KwPerM3
		}
		return pumps[i].PumpID < pumps[j].PumpID
	})
	sort.Slice(windowsFile.Windows, func(i, j int) bool {
		if windowsFile.Windows[i].Tariff != windowsFile.Windows[j].Tariff {
			return windowsFile.Windows[i].Tariff < windowsFile.Windows[j].Tariff
		}
		return windowsFile.Windows[i].Window < windowsFile.Windows[j].Window
	})

	totalDemand := 0.0
	for _, zone := range zones {
		totalDemand += zone.DemandM3
	}
	targetFlow := totalDemand * cfg.TargetServedFraction
	districtTargets := map[string]float64{}
	totalMid := 0.0
	for _, district := range sortedDistricts(quotasFile.Districts) {
		q := quotasFile.Districts[district]
		mid := (q.MinShare + q.MaxShare) / 2.0
		districtTargets[district] = mid
		totalMid += mid
	}
	for _, district := range sortedDistricts(quotasFile.Districts) {
		districtTargets[district] = districtTargets[district] / totalMid * targetFlow
	}

	tankUsed := map[string]float64{}
	pumpWindowFlow := map[string]float64{}
	windowEnergy := map[int]float64{}
	windowChlorine := map[int]float64{}
	windowCoagulant := map[int]float64{}
	windowCounts := map[int]int{}
	corridorFlow := map[string]float64{}
	corridorBoost := map[string]int{}
	districtFlow := map[string]float64{}
	var plan []PlanRow

	for _, zone := range zones {
		chlorine, coagulant, ok := doseForZone(zone, cfg)
		if !ok {
			continue
		}
		mode := modeForZone(zone)
		type candidate struct {
			pump  Pump
			tank  Tank
			win   Window
			score float64
			mode  string
		}
		best := candidate{score: math.Inf(1)}
		found := false
		for _, pump := range pumps {
			tank := tankByID[pump.TankID]
			if tank.District != zone.District || tank.PressureClass != zone.PressureClass || pump.PressureClass != zone.PressureClass {
				continue
			}
			for _, win := range windowsFile.Windows {
				if win.Window < zone.EarliestWindow || win.Window > zone.LatestWindow {
					continue
				}
				flow := zone.DemandM3
				pumpKey := fmt.Sprintf("%s|%d", pump.PumpID, win.Window)
				corridorKey := fmt.Sprintf("%s|%d", zone.HydraulicCorridor, win.Window)
				chosenMode := mode
				if chosenMode == "BOOST" && corridorBoost[corridorKey] >= cfg.MaxBoostPerCorridorWindow {
					chosenMode = "BUFFER"
				}
				if tankUsed[tank.TankID]+flow > tank.AvailableVolumeM3+1e-9 {
					continue
				}
				if pumpWindowFlow[pumpKey]+flow > pump.MaxFlowM3H*win.DurationH+1e-9 {
					continue
				}
				if windowEnergy[win.Window]+flow*pump.KwPerM3 > win.EnergyCapKwh+1e-9 {
					continue
				}
				if windowChlorine[win.Window]+chemKg(chlorine, flow) > win.ChlorineCapKg+1e-9 {
					continue
				}
				if windowCoagulant[win.Window]+chemKg(coagulant, flow) > win.CoagulantCapKg+1e-9 {
					continue
				}
				if corridorFlow[corridorKey]+flow > cfg.CorridorWindowFlowCapM3+1e-9 {
					continue
				}
				targetRatio := (districtFlow[zone.District] + flow) / math.Max(1.0, districtTargets[zone.District])
				overTarget := math.Max(0, targetRatio-1.0)
				score := win.Tariff*flow*0.08 + float64(windowCounts[win.Window])*14.0
				score += tankUsed[tank.TankID] / math.Max(1.0, tank.AvailableVolumeM3) * 90.0
				score += pumpWindowFlow[pumpKey] / math.Max(1.0, pump.MaxFlowM3H*win.DurationH) * 60.0
				score += overTarget * overTarget * 900.0
				score += pump.KwPerM3 * flow * 3.0
				if !found || score < best.score || (math.Abs(score-best.score) < 1e-9 && pump.PumpID < best.pump.PumpID) {
					best = candidate{pump: pump, tank: tank, win: win, score: score, mode: chosenMode}
					found = true
				}
			}
		}
		if !found {
			if zone.Mandatory {
				panic("mandatory zone could not be assigned: " + zone.ZoneID)
			}
			continue
		}

		row := PlanRow{
			ZoneID:           zone.ZoneID,
			TankID:           best.tank.TankID,
			PumpID:           best.pump.PumpID,
			Window:           best.win.Window,
			FlowM3:           round6(zone.DemandM3),
			ChlorineDoseMgL:  chlorine,
			CoagulantDoseMgL: coagulant,
			PriorityRank:     len(plan) + 1,
			TreatmentMode:    best.mode,
		}
		plan = append(plan, row)
		pumpKey := fmt.Sprintf("%s|%d", best.pump.PumpID, best.win.Window)
		corridorKey := fmt.Sprintf("%s|%d", zone.HydraulicCorridor, best.win.Window)
		tankUsed[best.tank.TankID] += row.FlowM3
		pumpWindowFlow[pumpKey] += row.FlowM3
		windowEnergy[best.win.Window] += row.FlowM3 * best.pump.KwPerM3
		windowChlorine[best.win.Window] += chemKg(row.ChlorineDoseMgL, row.FlowM3)
		windowCoagulant[best.win.Window] += chemKg(row.CoagulantDoseMgL, row.FlowM3)
		windowCounts[best.win.Window]++
		corridorFlow[corridorKey] += row.FlowM3
		if row.TreatmentMode == "BOOST" {
			corridorBoost[corridorKey]++
		}
		districtFlow[zone.District] += row.FlowM3
	}

	if len(plan) < cfg.MinAssigned {
		panic(fmt.Sprintf("assigned only %d rows", len(plan)))
	}

	outPlan, err := os.Create(outputDir + "/treatment_plan.jsonl")
	if err != nil {
		panic(err)
	}
	enc := json.NewEncoder(outPlan)
	for _, row := range plan {
		if err := enc.Encode(row); err != nil {
			panic(err)
		}
	}
	outPlan.Close()

	summary := Summary{
		AssignedCount:    len(plan),
		WindowCounts:     map[string]int{},
		DistrictCounts:   map[string]int{},
		TankCounts:       map[string]int{},
		ModeCounts:       map[string]int{},
		TotalFlowM3:      0,
		TotalEnergyKwh:   0,
		TotalChlorineKg:  0,
		TotalCoagulantKg: 0,
	}
	zoneByID := map[string]Zone{}
	for _, zone := range zones {
		zoneByID[zone.ZoneID] = zone
	}
	for _, row := range plan {
		zone := zoneByID[row.ZoneID]
		pump := pumpByID[row.PumpID]
		winKey := fmt.Sprintf("%d", row.Window)
		summary.WindowCounts[winKey]++
		summary.DistrictCounts[zone.District]++
		summary.TankCounts[row.TankID]++
		summary.ModeCounts[row.TreatmentMode]++
		summary.TotalFlowM3 += row.FlowM3
		summary.TotalEnergyKwh += row.FlowM3 * pump.KwPerM3
		summary.TotalChlorineKg += chemKg(row.ChlorineDoseMgL, row.FlowM3)
		summary.TotalCoagulantKg += chemKg(row.CoagulantDoseMgL, row.FlowM3)
	}
	summary.TotalFlowM3 = round6(summary.TotalFlowM3)
	summary.TotalEnergyKwh = round6(summary.TotalEnergyKwh)
	summary.TotalChlorineKg = round6(summary.TotalChlorineKg)
	summary.TotalCoagulantKg = round6(summary.TotalCoagulantKg)

	outSummary, err := os.Create(outputDir + "/plan_summary.json")
	if err != nil {
		panic(err)
	}
	sumEnc := json.NewEncoder(outSummary)
	sumEnc.SetIndent("", "  ")
	if err := sumEnc.Encode(summary); err != nil {
		panic(err)
	}
	outSummary.Close()
}
