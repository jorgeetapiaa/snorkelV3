# The IPv6 address-plan audit

The audit reads the plan (`data/plan.json`) and the host sheet
(`data/hosts.csv`) and publishes one document at `/output/audit.json`. Two
runs over the same inputs publish identical bytes.

## The host sheet

`data/hosts.csv` has a header row and then one row per host, with columns
`name`, `mac`, `address`, `mode`. `mode` is `static` or `slaac`. The
hardware address and the IPv6 address follow the shapes in docs/PLAN.md; a
bad hardware address, a bad IPv6 address or an unknown mode is a data
problem that stops the run.

## Subnets

Each subnet is published in numeric prefix order with its `name`, its
`prefix` and `router_anycast` in canonical form, and `hosts`, the number of
sheet hosts whose address falls in it. The `router_anycast` is the subnet's
all-zero interface id address (its network address), reserved for the
routers and never a host.

## Conflicts

Every host is judged against the plan. A host can raise more than one
finding; a host whose address no subnet covers raises only `foreign-address`
and is judged no further.

- `duplicate-address`: one address held by two or more hosts. One entry per
  address; `mac` carries the first holder in canonical order and `detail`
  reads `held by` followed by every holder in canonical order joined with
  ` and ` (for example `held by 52:54:00:aa:bb:01 and 52:54:00:aa:bb:02`).
- `foreign-address`: no subnet in the plan covers the address; `detail`
  reads `no subnet in the plan covers this address`.
- `anycast-squat`: the address is the subnet-router anycast (the all-zero
  interface id) of its subnet; `detail` reads `subnet-router anycast of `
  followed by the prefix.
- `reserved-hit`: the address sits inside a reserved block of its subnet;
  `detail` reads `inside reserved block ` followed by the block as
  `first-last`.
- `eui64-mismatch`: a host in `slaac` mode holds an address other than the
  one the modified EUI-64 rule forms from its hardware address in its
  subnet's prefix; `detail` reads the hardware address, ` in `, the prefix,
  ` forms `, and the address it should hold.

Every address and every hardware address anywhere in the document, in a
field or inside a detail, is written in canonical form; the layout it
arrived in never shows through. Conflicts are ordered by type, then by the
address as a 128-bit value, then by hardware address.

## The document

`/output/audit.json` carries `site`, `subnets`, `plan_defects` (ordered by
type, then subnet, then detail), `conflicts`, and `counters` with exactly
`subnets`, `hosts`, `plan_defects`, `conflicts`. None of this is specific to
tonight's files: a different site's plan and sheet has to come out right
under the same rules.
