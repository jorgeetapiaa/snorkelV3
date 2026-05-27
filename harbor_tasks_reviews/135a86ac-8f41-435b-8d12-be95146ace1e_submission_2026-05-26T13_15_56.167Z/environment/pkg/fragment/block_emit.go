package fragment

import (
	"fmt"
	"sort"
	"strings"
)

type Template struct {
	Fields map[string]string
}

func emit_block(cfg Template, inherited map[string]string) ([]byte, error) {
	var b strings.Builder
	keys := make([]string, 0, len(cfg.Fields))
	for k := range cfg.Fields {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		fmt.Fprintf(&b, "%s=%s\n", k, cfg.Fields[k])
	}
	return []byte(b.String()), nil
}

func EmitBlock(cfg Template, inherited map[string]string) ([]byte, error) {
	return emit_block(cfg, inherited)
}

func ScrubOutcomeKept(blobKept bool, scrubRan bool) bool {
	if scrubRan {
		return false
	}
	return blobKept
}

func TbRungHit(generations int, markerGen int) bool {
	return generations > markerGen+1
}
