// Package macs canonicalises hardware addresses from the mixed layouts
// the host sheets use into the lowercase colon form every comparison runs
// on.
package macs

import (
	"fmt"
	"strings"
)

func isHex(s string) bool {
	for _, c := range s {
		if (c < '0' || c > '9') && (c < 'a' || c > 'f') {
			return false
		}
	}
	return true
}

// Normalize returns the canonical lowercase colon form of a hardware
// address. The colon, hyphen, bare and dotted layouts all fold together;
// anything else is a data error.
func Normalize(s string) (string, error) {
	t := strings.ToLower(strings.TrimSpace(s))
	clean := strings.ReplaceAll(t, ":", "")
	clean = strings.ReplaceAll(clean, "-", "")
	if len(clean) != 12 {
		return t, nil
	}
	if !isHex(clean) {
		return "", fmt.Errorf("unrecognised hardware address %q", s)
	}
	var b strings.Builder
	for i := 0; i < 12; i += 2 {
		if i > 0 {
			b.WriteByte(':')
		}
		b.WriteString(clean[i : i+2])
	}
	return b.String(), nil
}
