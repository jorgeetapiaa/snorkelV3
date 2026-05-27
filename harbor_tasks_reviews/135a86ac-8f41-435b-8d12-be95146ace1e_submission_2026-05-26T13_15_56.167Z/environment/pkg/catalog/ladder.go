package catalog

import (
	"encoding/json"
	"os"
)

type LadderFile struct {
	FlipGen int `json:"flip_gen"`
}

func LoadFlipGen() int {
	raw, err := os.ReadFile("/app/fixtures/profile_ladder.json")
	if err != nil {
		return 4
	}
	var lf LadderFile
	if json.Unmarshal(raw, &lf) != nil || lf.FlipGen <= 0 {
		return 4
	}
	return lf.FlipGen
}
