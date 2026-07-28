package v6addr

import "testing"

func TestParseFormatRoundTrip(t *testing.T) {
	for _, s := range []string{"2001:db8:1::10", "fe80::1", "::1", "::",
		"2001:db8:100::", "2001:db8:0:1:2:3:4:5"} {
		a, err := Parse(s)
		if err != nil {
			t.Fatalf("Parse(%q): %v", s, err)
		}
		if got := a.Format(); got != s {
			t.Errorf("round trip %q -> %q", s, got)
		}
	}
}

func TestParseRejects(t *testing.T) {
	for _, s := range []string{"", "2001::db8::1", "gggg::1", "1:2:3:4:5:6:7",
		"1:2:3:4:5:6:7:8:9", "12345::1", "::ffff:1.2.3.4"} {
		if _, err := Parse(s); err == nil {
			t.Errorf("Parse(%q) should have failed", s)
		}
	}
}

func TestCompare(t *testing.T) {
	a, _ := Parse("2001:db8::1")
	b, _ := Parse("2001:db8::2")
	if Compare(a, b) >= 0 || Compare(b, a) <= 0 || Compare(a, a) != 0 {
		t.Error("ordering wrong")
	}
}

func TestSolicitedNode(t *testing.T) {
	a, _ := Parse("2001:db8:1::abcd")
	want, _ := Parse("ff02::1:ff00:abcd")
	if Compare(SolicitedNode(a), want) != 0 {
		t.Errorf("solicited-node = %s", SolicitedNode(a).Format())
	}
}
