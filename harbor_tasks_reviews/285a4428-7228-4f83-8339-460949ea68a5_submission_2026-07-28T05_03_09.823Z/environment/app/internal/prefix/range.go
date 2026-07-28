package prefix

import "netops/ip6plan/internal/v6addr"

// Range is an inclusive span of addresses, first through last.
type Range struct {
	Start, End v6addr.Addr
}

// Contains reports whether an address sits inside the span, both ends
// included.
func (r Range) Contains(a v6addr.Addr) bool {
	return v6addr.Compare(r.Start, a) <= 0 && v6addr.Compare(a, r.End) < 0
}

// String renders the span as first-last in canonical form.
func (r Range) String() string {
	return r.Start.Format() + "-" + r.End.Format()
}
