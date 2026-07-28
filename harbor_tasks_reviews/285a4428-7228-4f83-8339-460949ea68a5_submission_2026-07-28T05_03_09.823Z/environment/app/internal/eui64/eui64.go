// Package eui64 derives the modified EUI-64 interface id, and the SLAAC
// address in a prefix, from a canonical hardware address.
package eui64

import (
	"fmt"
	"strconv"
	"strings"

	"netops/ip6plan/internal/prefix"
	"netops/ip6plan/internal/v6addr"
)

// InterfaceID builds the modified EUI-64 interface id from a canonical
// colon-form MAC: ff:fe is inserted in the middle and the universal/local
// bit (0x02 of the first octet) is inverted.
func InterfaceID(mac string) (uint64, error) {
	parts := strings.Split(mac, ":")
	if len(parts) != 6 {
		return 0, fmt.Errorf("bad hardware address %q", mac)
	}
	var b [6]byte
	for i, p := range parts {
		n, err := strconv.ParseUint(p, 16, 8)
		if err != nil {
			return 0, fmt.Errorf("bad hardware address %q", mac)
		}
		b[i] = byte(n)
	}
	iid := [8]byte{b[0], b[1], b[2], 0xff, 0xfe, b[3], b[4], b[5]}
	var lo uint64
	for _, x := range iid {
		lo = lo<<8 | uint64(x)
	}
	return lo, nil
}

// SLAAC returns the address a host with this hardware address forms by
// stateless autoconfiguration in the prefix: the prefix's network bits
// with the modified EUI-64 interface id in the low 64 bits.
func SLAAC(p prefix.Prefix, mac string) (v6addr.Addr, error) {
	iid, err := InterfaceID(mac)
	if err != nil {
		return v6addr.Addr{}, err
	}
	return v6addr.Addr{Hi: p.Base.Hi, Lo: iid}, nil
}
