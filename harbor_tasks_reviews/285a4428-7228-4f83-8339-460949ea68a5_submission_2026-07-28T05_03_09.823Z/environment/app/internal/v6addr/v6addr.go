// Package v6addr carries the 128-bit IPv6 address arithmetic the plan
// audit needs: parsing, the RFC 5952 canonical text form, ordering, and
// the solicited-node multicast address.
package v6addr

import (
	"fmt"
	"strconv"
	"strings"
)

// Addr is a 128-bit IPv6 address held as a high and a low 64-bit half.
type Addr struct {
	Hi, Lo uint64
}

// groups splits an address into its eight 16-bit groups, most significant
// first.
func (a Addr) groups() [8]uint16 {
	return [8]uint16{
		uint16(a.Hi >> 48), uint16(a.Hi >> 32), uint16(a.Hi >> 16), uint16(a.Hi),
		uint16(a.Lo >> 48), uint16(a.Lo >> 32), uint16(a.Lo >> 16), uint16(a.Lo),
	}
}

func fromGroups(g [8]uint16) Addr {
	hi := uint64(g[0])<<48 | uint64(g[1])<<32 | uint64(g[2])<<16 | uint64(g[3])
	lo := uint64(g[4])<<48 | uint64(g[5])<<32 | uint64(g[6])<<16 | uint64(g[7])
	return Addr{Hi: hi, Lo: lo}
}

// Parse reads an IPv6 address in hex-group form, with at most one "::"
// run. Embedded IPv4 is not accepted.
func Parse(s string) (Addr, error) {
	bad := func() (Addr, error) { return Addr{}, fmt.Errorf("bad address %q", s) }
	t := strings.ToLower(strings.TrimSpace(s))
	if t == "" || strings.Contains(t, ".") {
		return bad()
	}
	var head, tail []uint16
	if i := strings.Index(t, "::"); i >= 0 {
		if strings.Index(t[i+1:], "::") >= 0 {
			return bad()
		}
		left, right := t[:i], t[i+2:]
		var err error
		if left != "" {
			if head, err = parseGroups(left); err != nil {
				return bad()
			}
		}
		if right != "" {
			if tail, err = parseGroups(right); err != nil {
				return bad()
			}
		}
		if len(head)+len(tail) >= 8 {
			return bad()
		}
		var g [8]uint16
		copy(g[:], head)
		copy(g[8-len(tail):], tail)
		return fromGroups(g), nil
	}
	full, err := parseGroups(t)
	if err != nil || len(full) != 8 {
		return bad()
	}
	var g [8]uint16
	copy(g[:], full)
	return fromGroups(g), nil
}

func parseGroups(s string) ([]uint16, error) {
	parts := strings.Split(s, ":")
	out := make([]uint16, 0, len(parts))
	for _, p := range parts {
		if p == "" || len(p) > 4 {
			return nil, fmt.Errorf("bad group %q", p)
		}
		n, err := strconv.ParseUint(p, 16, 16)
		if err != nil {
			return nil, err
		}
		out = append(out, uint16(n))
	}
	return out, nil
}

// Format renders the address in the RFC 5952 canonical form: lowercase,
// leading zeros in each group suppressed, and the longest run of two or
// more all-zero groups replaced by "::" (the leftmost such run when two
// are equally long). A single zero group is never shortened to "::".
func (a Addr) Format() string {
	g := a.groups()
	bestStart, bestLen := -1, 0
	i := 0
	for i < 8 {
		if g[i] != 0 {
			i++
			continue
		}
		j := i
		for j < 8 && g[j] == 0 {
			j++
		}
		if j-i >= 2 && bestStart < 0 {
			bestStart, bestLen = i, j-i
		}
		i = j
	}
	if bestLen < 2 {
		bestStart = -1
	}
	var b strings.Builder
	for i := 0; i < 8; i++ {
		if i == bestStart {
			b.WriteString("::")
			i += bestLen - 1
			continue
		}
		if i > 0 && (bestStart < 0 || i != bestStart+bestLen) {
			b.WriteByte(':')
		}
		b.WriteString(strconv.FormatUint(uint64(g[i]), 16))
	}
	return b.String()
}

// Compare orders two addresses by their 128-bit value: -1, 0 or 1.
func Compare(a, b Addr) int {
	if a.Hi != b.Hi {
		if a.Hi < b.Hi {
			return -1
		}
		return 1
	}
	if a.Lo != b.Lo {
		if a.Lo < b.Lo {
			return -1
		}
		return 1
	}
	return 0
}

// Or returns the bitwise OR of two addresses.
func (a Addr) Or(o Addr) Addr { return Addr{Hi: a.Hi | o.Hi, Lo: a.Lo | o.Lo} }

// SolicitedNode returns the solicited-node multicast address for a target,
// ff02::1:ff00:0/104 with the low 24 bits of the target filled in.
func SolicitedNode(a Addr) Addr {
	return Addr{
		Hi: uint64(0xff02) << 48,
		Lo: uint64(1)<<32 | uint64(0xff)<<24 | (a.Lo & 0xffffff),
	}
}
