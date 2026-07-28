package prefix

import (
	"testing"

	"netops/ip6plan/internal/v6addr"
)

func TestParseRejectsUnaligned(t *testing.T) {
	if _, err := Parse("2001:db8:1::1/64"); err == nil {
		t.Error("host bits in base should be rejected")
	}
	if _, err := Parse("2001:db8:1::/129"); err == nil {
		t.Error("bad length should be rejected")
	}
}

func TestContainsSlash64(t *testing.T) {
	p, err := Parse("2001:db8:1::/64")
	if err != nil {
		t.Fatal(err)
	}
	in, _ := v6addr.Parse("2001:db8:1::abcd")
	out, _ := v6addr.Parse("2001:db8:2::1")
	if !p.Contains(in) || p.Contains(out) {
		t.Error("containment wrong for /64")
	}
}

func TestOverlaps(t *testing.T) {
	a, _ := Parse("2001:db8::/32")
	b, _ := Parse("2001:db8:1::/64")
	c, _ := Parse("2001:db9::/32")
	if !a.Overlaps(b) || !b.Overlaps(a) {
		t.Error("/32 should overlap /64 inside it")
	}
	if a.Overlaps(c) {
		t.Error("disjoint /32s should not overlap")
	}
}
