// Package planfile loads the IPv6 addressing plan: the site's subnets,
// their gateways and their reserved blocks.
package planfile

import (
	"encoding/json"
	"fmt"
	"os"
	"sort"

	"netops/ip6plan/internal/prefix"
	"netops/ip6plan/internal/v6addr"
)

// Subnet is one declared network.
type Subnet struct {
	Name     string
	Prefix   prefix.Prefix
	Gateway  v6addr.Addr
	Reserved []prefix.Range
}

// Plan is the whole site plan in numeric prefix order.
type Plan struct {
	Site    string
	Subnets []Subnet
}

type rawRange struct {
	Start string `json:"start"`
	End   string `json:"end"`
}

type rawSubnet struct {
	Name     string     `json:"name"`
	Prefix   string     `json:"prefix"`
	Gateway  string     `json:"gateway"`
	Reserved []rawRange `json:"reserved"`
}

type rawPlan struct {
	Site    string      `json:"site"`
	Subnets []rawSubnet `json:"subnets"`
}

// Load reads and validates the plan file. A prefix off its network
// boundary, a gateway outside its subnet, or a reserved span running
// backwards is a data error that stops the run.
func Load(path string) (Plan, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return Plan{}, err
	}
	var rp rawPlan
	if err := json.Unmarshal(raw, &rp); err != nil {
		return Plan{}, fmt.Errorf("plan %s: %w", path, err)
	}
	if rp.Site == "" {
		return Plan{}, fmt.Errorf("plan %s: missing site", path)
	}
	var subs []Subnet
	for _, rs := range rp.Subnets {
		p, err := prefix.Parse(rs.Prefix)
		if err != nil {
			return Plan{}, fmt.Errorf("plan %s: %w", path, err)
		}
		gw, err := v6addr.Parse(rs.Gateway)
		if err != nil {
			return Plan{}, fmt.Errorf("plan %s: %w", path, err)
		}
		if !p.Contains(gw) {
			return Plan{}, fmt.Errorf("plan %s: gateway %s is outside %s", path, rs.Gateway, p)
		}
		var res []prefix.Range
		for _, rr := range rs.Reserved {
			s, err := v6addr.Parse(rr.Start)
			if err != nil {
				return Plan{}, fmt.Errorf("plan %s: %w", path, err)
			}
			e, err := v6addr.Parse(rr.End)
			if err != nil {
				return Plan{}, fmt.Errorf("plan %s: %w", path, err)
			}
			if v6addr.Compare(s, e) > 0 {
				return Plan{}, fmt.Errorf("plan %s: reserved span %s runs backwards", path, prefix.Range{Start: s, End: e})
			}
			res = append(res, prefix.Range{Start: s, End: e})
		}
		subs = append(subs, Subnet{Name: rs.Name, Prefix: p, Gateway: gw, Reserved: res})
	}
	sort.SliceStable(subs, func(i, j int) bool {
		if c := v6addr.Compare(subs[i].Prefix.Base, subs[j].Prefix.Base); c != 0 {
			return c < 0
		}
		return subs[i].Prefix.Bits < subs[j].Prefix.Bits
	})
	return Plan{Site: rp.Site, Subnets: subs}, nil
}
