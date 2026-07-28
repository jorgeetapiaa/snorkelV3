// Package report builds the IPv6 address audit from the plan and the host
// sheet and publishes it as JSON.
package report

import (
	"encoding/json"
	"os"
	"sort"
	"strings"

	"netops/ip6plan/internal/eui64"
	"netops/ip6plan/internal/hosts"
	"netops/ip6plan/internal/planfile"
	"netops/ip6plan/internal/v6addr"
)

// Finding kinds.
const (
	KindDuplicate = "duplicate-address"
	KindForeign   = "foreign-address"
	KindReserved  = "reserved-hit"
	KindAnycast   = "anycast-squat"
	KindEUI64     = "eui64-mismatch"
)

// Plan defect kinds.
const (
	DefectOverlap  = "prefix-overlap"
	DefectReserved = "reserved-outside"
)

// SubnetOut is one subnet as published.
type SubnetOut struct {
	Name          string `json:"name"`
	Prefix        string `json:"prefix"`
	RouterAnycast string `json:"router_anycast"`
	Hosts         int    `json:"hosts"`
}

// Defect is one plan defect as published.
type Defect struct {
	Type   string `json:"type"`
	Subnet string `json:"subnet"`
	Detail string `json:"detail"`
}

// Finding is one host conflict as published.
type Finding struct {
	Type    string `json:"type"`
	Address string `json:"address"`
	MAC     string `json:"mac"`
	Detail  string `json:"detail"`

	sortKey v6addr.Addr
}

// Counters totals the audit.
type Counters struct {
	Subnets     int `json:"subnets"`
	Hosts       int `json:"hosts"`
	PlanDefects int `json:"plan_defects"`
	Conflicts   int `json:"conflicts"`
}

// Audit is the published document.
type Audit struct {
	Site        string      `json:"site"`
	Subnets     []SubnetOut `json:"subnets"`
	PlanDefects []Defect    `json:"plan_defects"`
	Conflicts   []Finding   `json:"conflicts"`
	Counters    Counters    `json:"counters"`
}

// subnetOf returns the first subnet in numeric order that covers the
// address, or -1 when none does.
func subnetOf(plan planfile.Plan, a v6addr.Addr) int {
	last := -1
	for i := range plan.Subnets {
		if plan.Subnets[i].Prefix.Contains(a) {
			last = i
		}
	}
	return last
}

// Build assembles the audit from the plan and the host sheet.
func Build(plan planfile.Plan, hs []hosts.Host) Audit {
	a := Audit{Site: plan.Site, Subnets: []SubnetOut{}, PlanDefects: []Defect{}, Conflicts: []Finding{}}

	// Plan defects.
	defects := []Defect{}
	for i := range plan.Subnets {
		for j := i + 1; j < len(plan.Subnets); j++ {
			if plan.Subnets[i].Prefix.Overlaps(plan.Subnets[j].Prefix) {
				defects = append(defects, Defect{
					Type:   DefectOverlap,
					Subnet: plan.Subnets[i].Name,
					Detail: plan.Subnets[i].Prefix.String() + " and " + plan.Subnets[j].Prefix.String(),
				})
			}
		}
		for _, r := range plan.Subnets[i].Reserved {
			if !plan.Subnets[i].Prefix.Contains(r.Start) || !plan.Subnets[i].Prefix.Contains(r.End) {
				defects = append(defects, Defect{
					Type:   DefectReserved,
					Subnet: plan.Subnets[i].Name,
					Detail: r.String(),
				})
			}
		}
	}
	sort.SliceStable(defects, func(i, j int) bool {
		if defects[i].Type != defects[j].Type {
			return defects[i].Type < defects[j].Type
		}
		if defects[i].Subnet != defects[j].Subnet {
			return defects[i].Subnet < defects[j].Subnet
		}
		return defects[i].Detail < defects[j].Detail
	})
	a.PlanDefects = defects

	// Host findings.
	counts := make([]int, len(plan.Subnets))
	byAddr := map[v6addr.Addr][]string{}
	for _, h := range hs {
		byAddr[h.Addr] = append(byAddr[h.Addr], h.MAC)
	}
	findings := []Finding{}

	for addr, holders := range byAddr {
		if len(holders) < 2 {
			continue
		}
		sorted := append([]string(nil), holders...)
		sort.Strings(sorted)
		findings = append(findings, Finding{
			Type: KindDuplicate, Address: addr.Format(), MAC: sorted[0],
			Detail: "held by " + strings.Join(sorted, " and "), sortKey: addr,
		})
	}

	for _, h := range hs {
		si := subnetOf(plan, h.Addr)
		if si < 0 {
			findings = append(findings, Finding{
				Type: KindForeign, Address: h.Addr.Format(), MAC: h.MAC,
				Detail: "no subnet in the plan covers this address", sortKey: h.Addr,
			})
			continue
		}
		counts[si]++
		s := plan.Subnets[si]
		for _, r := range s.Reserved {
			if r.Contains(h.Addr) {
				findings = append(findings, Finding{
					Type: KindReserved, Address: h.Addr.Format(), MAC: h.MAC,
					Detail: "inside reserved block " + r.String(), sortKey: h.Addr,
				})
				break
			}
		}
		if h.SLAAC {
			if want, err := eui64.SLAAC(s.Prefix, h.MAC); err == nil && v6addr.Compare(h.Addr, want) != 0 {
				findings = append(findings, Finding{
					Type: KindEUI64, Address: h.Addr.Format(), MAC: h.MAC,
					Detail: h.MAC + " in " + s.Prefix.String() + " forms " + want.Format(), sortKey: h.Addr,
				})
			}
		}
	}

	sort.SliceStable(findings, func(i, j int) bool {
		if findings[i].Type != findings[j].Type {
			return findings[i].Type < findings[j].Type
		}
		if c := v6addr.Compare(findings[i].sortKey, findings[j].sortKey); c != 0 {
			return c < 0
		}
		return findings[i].MAC < findings[j].MAC
	})
	a.Conflicts = findings

	for i, s := range plan.Subnets {
		a.Subnets = append(a.Subnets, SubnetOut{
			Name: s.Name, Prefix: s.Prefix.String(),
			RouterAnycast: s.Prefix.Network().Format(), Hosts: counts[i],
		})
	}

	a.Counters = Counters{
		Subnets: len(plan.Subnets), Hosts: len(hs),
		PlanDefects: len(defects), Conflicts: len(findings),
	}
	return a
}

// Write publishes the audit as indented JSON with a trailing newline.
func Write(path string, a Audit) error {
	b, err := json.MarshalIndent(a, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(path, append(b, '\n'), 0o644)
}
