// Package hosts loads the host sheet: each host's hardware address, its
// assigned IPv6 address, and whether that address is meant to be formed
// by stateless autoconfiguration.
package hosts

import (
	"encoding/csv"
	"fmt"
	"os"
	"strings"

	"netops/ip6plan/internal/macs"
	"netops/ip6plan/internal/v6addr"
)

// Host is one assignment from the sheet.
type Host struct {
	Name  string
	MAC   string // canonical lowercase colon form
	Addr  v6addr.Addr
	SLAAC bool
}

// Load reads and validates the host sheet. Columns are name, mac, address
// and mode; mode is "static" or "slaac". A bad hardware address, a bad
// IPv6 address or an unknown mode is a data error that stops the run.
func Load(path string) ([]Host, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	r := csv.NewReader(f)
	r.FieldsPerRecord = -1
	rows, err := r.ReadAll()
	if err != nil {
		return nil, fmt.Errorf("hosts %s: %w", path, err)
	}
	var out []Host
	for i, row := range rows {
		if i == 0 && len(row) > 0 && strings.EqualFold(strings.TrimSpace(row[0]), "name") {
			continue
		}
		if len(row) == 0 || (len(row) == 1 && strings.TrimSpace(row[0]) == "") {
			continue
		}
		if len(row) != 4 {
			return nil, fmt.Errorf("hosts %s: row %d: want 4 fields", path, i+1)
		}
		mac, err := macs.Normalize(row[1])
		if err != nil {
			return nil, fmt.Errorf("hosts %s: row %d: %w", path, i+1, err)
		}
		addr, err := v6addr.Parse(row[2])
		if err != nil {
			return nil, fmt.Errorf("hosts %s: row %d: %w", path, i+1, err)
		}
		mode := strings.ToLower(strings.TrimSpace(row[3]))
		if mode != "static" && mode != "slaac" {
			return nil, fmt.Errorf("hosts %s: row %d: unknown mode %q", path, i+1, row[3])
		}
		out = append(out, Host{Name: strings.TrimSpace(row[0]), MAC: mac, Addr: addr, SLAAC: mode == "slaac"})
	}
	return out, nil
}
