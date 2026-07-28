// Package prefix carries IPv6 prefix arithmetic over the full 128 bits:
// containment, overlap, and the network (all-zero interface id) address.
package prefix

import (
	"fmt"
	"strconv"
	"strings"

	"netops/ip6plan/internal/v6addr"
)

// Prefix is a canonical IPv6 network: Base has all bits below Bits clear.
type Prefix struct {
	Base v6addr.Addr
	Bits int
}

// maskFor returns the 128-bit mask with the top bits set.
func maskFor(bits int) v6addr.Addr {
	switch {
	case bits <= 0:
		return v6addr.Addr{}
	case bits < 64:
		return v6addr.Addr{Hi: ^uint64(0) << (64 - bits)}
	case bits == 64:
		return v6addr.Addr{Hi: ^uint64(0)}
	case bits < 128:
		return v6addr.Addr{Hi: ^uint64(0), Lo: ^uint64(0) << (128 - bits)}
	default:
		return v6addr.Addr{Hi: ^uint64(0), Lo: ^uint64(0)}
	}
}

func and(a, m v6addr.Addr) v6addr.Addr {
	return v6addr.Addr{Hi: a.Hi & m.Hi, Lo: a.Lo & m.Lo}
}

// Parse reads a prefix like 2001:db8:1::/64. The base must be on its
// network boundary across all 128 bits; host bits set below the prefix
// length are a data error.
func Parse(s string) (Prefix, error) {
	bad := func() (Prefix, error) { return Prefix{}, fmt.Errorf("bad prefix %q", s) }
	slash := strings.IndexByte(s, '/')
	if slash < 0 {
		return bad()
	}
	base, err := v6addr.Parse(s[:slash])
	if err != nil {
		return bad()
	}
	bits, err := strconv.Atoi(s[slash+1:])
	if err != nil || bits < 0 || bits > 128 {
		return bad()
	}
	m := maskFor(bits)
	if and(base, v6addr.Addr{Hi: ^m.Hi, Lo: ^m.Lo}) != (v6addr.Addr{}) {
		return Prefix{}, fmt.Errorf("prefix %q is not on its network boundary", s)
	}
	return Prefix{Base: base, Bits: bits}, nil
}

// Network is the prefix's all-zero interface id (subnet-router anycast)
// address.
func (p Prefix) Network() v6addr.Addr { return p.Base }

// Contains reports whether an address sits inside the prefix, comparing
// all 128 bits.
func (p Prefix) Contains(a v6addr.Addr) bool {
	m := maskFor(p.Bits)
	return a.Hi&m.Hi == p.Base.Hi
}

// Overlaps reports whether two prefixes share any address. IPv6 prefixes
// nest or are disjoint, so the wider one either contains the other's base
// or they are separate.
func (p Prefix) Overlaps(o Prefix) bool {
	if p.Bits <= o.Bits {
		return p.Contains(o.Base)
	}
	return o.Contains(p.Base)
}

// String renders the prefix back to canonical text.
func (p Prefix) String() string {
	return p.Base.Format() + "/" + strconv.Itoa(p.Bits)
}
