package sim

type ScenarioRow struct {
	ID                      string `json:"id"`
	PathAligned             bool   `json:"path_aligned"`
	FacetsCoherent          bool   `json:"facets_coherent"`
	ExportParity            bool   `json:"export_parity"`
	ReplayRetained          bool   `json:"replay_retained"`
	ProfileDivergenceOK     bool   `json:"profile_divergence_ok"`
	RoutingPinnedOK         bool   `json:"routing_pinned_ok"`
	GenerationsRun          int    `json:"generations_run,omitempty"`
	FlipGeneration          int    `json:"flip_generation,omitempty"`
}

type Summary struct {
	Seed      uint64        `json:"seed"`
	Profile   string        `json:"profile"`
	Scenarios []ScenarioRow `json:"scenarios"`
}
