# The IPv6 address plan

The plan at `data/plan.json` declares the site's networks. Each subnet has a
name, its prefix, one gateway, and zero or more reserved blocks kept aside
for infrastructure. Everything the audit says about addresses is grounded
in the rules here.

## Addresses

Addresses are IPv6 in hex-group form, with at most one `::` run standing in
for a block of all-zero groups. Embedded IPv4 is not used. Every address is
held as its 128-bit value, and every comparison in the audit is on that
value: two addresses that name the same 128 bits are the same address
however they were spelled.

Wherever the audit writes an address back out it uses the RFC 5952 canonical
form: lowercase, the leading zeros of each group dropped, and the longest
run of two or more all-zero groups replaced by `::` (the leftmost such run
when two are equally long). A single zero group is never shortened to `::`.

## Prefixes

A prefix is written `address/length` with a length from 0 to 128. The base
must sit on the prefix boundary across all 128 bits; a base with any bit set
below its prefix length is a data problem that stops the run. Containment
and overlap are decided over all 128 bits, so a prefix longer than `/64`
(a `/127` point-to-point link, for instance) is judged on its low bits too.
The gateway must lie inside its subnet.

Reserved blocks are inclusive spans, first address through last; both ends
belong to the block. A span running backwards is a data problem.

## Hardware addresses

Hardware addresses appear in the host sheet in four layouts: colon
(`aa:bb:cc:dd:ee:ff`), hyphen (`aa-bb-cc-dd-ee-ff`), bare twelve hex digits,
and the dotted style network gear prints (`aabb.ccdd.eeff`). All four fold
to the canonical lowercase colon form, and every comparison and every
published `mac` uses that form. Anything else is a data problem that stops
the run.

## SLAAC and the modified EUI-64 interface id

A host in `slaac` mode is expected to hold the address stateless
autoconfiguration forms from its hardware address in its subnet's prefix:
the prefix's network bits, then the modified EUI-64 interface id in the low
64 bits. The interface id inserts `ff:fe` between the third and fourth
octets of the hardware address and inverts the universal/local bit, `0x02`
of the first octet. (A hardware address `aa:bb:cc:dd:ee:ff` forms the
interface id `a8bb:ccff:fedd:eeff`.)

## Plan defects

The audit reports the plan's own problems without stopping:

- `prefix-overlap`: two subnets share any address, containment included.
  Overlaps are reported, not repaired: while they stand, an address belongs
  to the first covering subnet in numeric prefix order.
- `reserved-outside`: a reserved block reaching beyond its subnet's prefix.
