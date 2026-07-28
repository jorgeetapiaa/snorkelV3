#!/usr/bin/env bash
# Oracle: bring the IPv6 address audit back in line with the documented
# rules (docs/PLAN.md, docs/AUDIT.md), rebuild, and publish the report.
#
# Seven departures from the documented audit are corrected:
#   1. the modified EUI-64 interface id was built without inverting the
#      universal/local bit, so every SLAAC address it forms is off in the
#      seventh bit; the rules invert 0x02 of the first octet.
#   2. the canonical text form compressed the first run of zero groups it
#      met rather than the longest, so some addresses printed with a
#      shorter run collapsed; the rules compress the longest run.
#   3. prefix containment compared only the high 64 bits, so prefixes
#      longer than /64 accepted addresses outside them; the rules compare
#      all 128 bits.
#   4. a host sitting on the subnet-router anycast (the all-zero interface
#      id) was never flagged; the rules report it.
#   5. when prefixes overlap, an address was charged to the last covering
#      subnet instead of the first in numeric order; the rules take the
#      first.
#   6. the dotted hardware-address layout network gear prints fell through
#      canonicalisation unchanged (and garbage passed with it); the rules
#      fold all four layouts and stop on anything else.
#   7. the reserved span excluded its last address, so a host on the final
#      address of a reserved block slipped past; the block is inclusive.

set -euo pipefail

python3 - <<'PY'
import pathlib

def patch(path, old, new):
    p = pathlib.Path(path)
    s = p.read_text()
    assert s.count(old) == 1, f"{path}: pattern not found exactly once"
    p.write_text(s.replace(old, new))

# --- eui64 ---
patch("/app/internal/eui64/eui64.go",
'\tiid := [8]byte{b[0], b[1], b[2], 0xff, 0xfe, b[3], b[4], b[5]}',
'\tiid := [8]byte{b[0] ^ 0x02, b[1], b[2], 0xff, 0xfe, b[3], b[4], b[5]}')

# --- format ---
patch("/app/internal/v6addr/v6addr.go",
'\t\tif j-i >= 2 && bestStart < 0 {\n\t\t\tbestStart, bestLen = i, j-i\n\t\t}',
'\t\tif j-i > bestLen {\n\t\t\tbestStart, bestLen = i, j-i\n\t\t}')

# --- contains ---
patch("/app/internal/prefix/prefix.go",
'func (p Prefix) Contains(a v6addr.Addr) bool {\n\tm := maskFor(p.Bits)\n\treturn a.Hi&m.Hi == p.Base.Hi\n}',
'func (p Prefix) Contains(a v6addr.Addr) bool {\n\treturn and(a, maskFor(p.Bits)) == p.Base\n}')

# --- anycast ---
patch("/app/internal/report/report.go",
'\t\ts := plan.Subnets[si]\n\t\tfor _, r := range s.Reserved {',
'\t\ts := plan.Subnets[si]\n\t\tif v6addr.Compare(h.Addr, s.Prefix.Network()) == 0 {\n\t\t\tfindings = append(findings, Finding{\n\t\t\t\tType: KindAnycast, Address: h.Addr.Format(), MAC: h.MAC,\n\t\t\t\tDetail: "subnet-router anycast of " + s.Prefix.String(), sortKey: h.Addr,\n\t\t\t})\n\t\t}\n\t\tfor _, r := range s.Reserved {')

# --- subnetof ---
patch("/app/internal/report/report.go",
'func subnetOf(plan planfile.Plan, a v6addr.Addr) int {\n\tlast := -1\n\tfor i := range plan.Subnets {\n\t\tif plan.Subnets[i].Prefix.Contains(a) {\n\t\t\tlast = i\n\t\t}\n\t}\n\treturn last\n}',
'func subnetOf(plan planfile.Plan, a v6addr.Addr) int {\n\tfor i := range plan.Subnets {\n\t\tif plan.Subnets[i].Prefix.Contains(a) {\n\t\t\treturn i\n\t\t}\n\t}\n\treturn -1\n}')

# --- macs ---
patch("/app/internal/macs/macs.go",
'\tclean := strings.ReplaceAll(t, ":", "")\n\tclean = strings.ReplaceAll(clean, "-", "")\n\tif len(clean) != 12 {\n\t\treturn t, nil\n\t}\n\tif !isHex(clean) {\n\t\treturn "", fmt.Errorf("unrecognised hardware address %q", s)\n\t}',
'\tclean := strings.ReplaceAll(t, ":", "")\n\tclean = strings.ReplaceAll(clean, "-", "")\n\tclean = strings.ReplaceAll(clean, ".", "")\n\tif len(clean) != 12 || !isHex(clean) {\n\t\treturn "", fmt.Errorf("unrecognised hardware address %q", s)\n\t}')

# --- reserved ---
patch("/app/internal/prefix/range.go",
'\treturn v6addr.Compare(r.Start, a) <= 0 && v6addr.Compare(a, r.End) < 0',
'\treturn v6addr.Compare(r.Start, a) <= 0 && v6addr.Compare(a, r.End) <= 0')

print("all patches applied")
PY

cd /app
make build
bash scripts/audit.sh
