"""Checks the published IPv6 address audit against the documented rules.

Everything is recomputed here, independently, from the plan and host sheet
under /app/data, following docs/PLAN.md and docs/AUDIT.md to the letter. The
plans and sheets the bespoke tests build are unlike the shipped ones on
purpose: SLAAC hosts, prefixes longer than /64, overlapping prefixes,
dotted hardware addresses, addresses on a reserved block's last slot, and
addresses whose canonical form turns on the longest zero run.
"""
import csv
import hashlib
import json
import os
import random
import subprocess
from pathlib import Path

import pytest

BIN = "/usr/local/bin/ip6plan"
DATA = Path("/app/data")
OUT = Path("/output")

PINS = {
    "plan.json": "efb45f5a8045baf2517dfd64456b1b7ef709f54f5ecfa7a0cec7a2873b6ec87b",
    "hosts.csv": "5ac681d02d17defe8b4b05a1ddc7d9f522dae9a46df0f0bc148d56634b548003",
}


# --------------------------------------------------------------------------
# Independent reference for the documented audit.
# --------------------------------------------------------------------------
def parse_addr(s):
    s = s.strip().lower()
    assert s and "." not in s, s
    if "::" in s:
        assert s.count("::") == 1, s
        left, right = s.split("::")
        lg = [int(x, 16) for x in left.split(":")] if left else []
        rg = [int(x, 16) for x in right.split(":")] if right else []
        assert len(lg) + len(rg) < 8, s
        groups = lg + [0] * (8 - len(lg) - len(rg)) + rg
    else:
        groups = [int(x, 16) for x in s.split(":")]
        assert len(groups) == 8, s
    v = 0
    for g in groups:
        assert 0 <= g <= 0xFFFF, s
        v = v << 16 | g
    return v


def fmt_addr(v):
    groups = [(v >> (16 * (7 - i))) & 0xFFFF for i in range(8)]
    best_start, best_len, i = -1, 0, 0
    while i < 8:
        if groups[i] != 0:
            i += 1
            continue
        j = i
        while j < 8 and groups[j] == 0:
            j += 1
        if j - i > best_len:
            best_start, best_len = i, j - i
        i = j
    if best_len < 2:
        return ":".join(format(g, "x") for g in groups)
    head = ":".join(format(g, "x") for g in groups[:best_start])
    tail = ":".join(format(g, "x") for g in groups[best_start + best_len:])
    return head + "::" + tail


def mask_for(bits):
    return 0 if bits <= 0 else ((1 << bits) - 1) << (128 - bits)


def parse_prefix(s):
    base_s, bits_s = s.rsplit("/", 1)
    base, bits = parse_addr(base_s), int(bits_s)
    assert 0 <= bits <= 128, s
    assert base & ~mask_for(bits) & ((1 << 128) - 1) == 0, s
    return base, bits


def contains(pfx, a):
    return a & mask_for(pfx[1]) == pfx[0]


def overlaps(p, o):
    return contains(p, o[0]) if p[1] <= o[1] else contains(o, p[0])


def pfx_str(pfx):
    return fmt_addr(pfx[0]) + "/" + str(pfx[1])


def macs_normalize(s):
    clean = s.strip().lower().replace(":", "").replace("-", "").replace(".", "")
    assert len(clean) == 12 and all(c in "0123456789abcdef" for c in clean), s
    return ":".join(clean[i:i + 2] for i in range(0, 12, 2))


def eui64_iid(mac):
    b = [int(x, 16) for x in mac.split(":")]
    iid = [b[0] ^ 0x02, b[1], b[2], 0xFF, 0xFE, b[3], b[4], b[5]]
    v = 0
    for x in iid:
        v = v << 8 | x
    return v


def slaac(pfx, mac):
    return (pfx[0] & mask_for(64)) | eui64_iid(mac)


def rng_str(r):
    return fmt_addr(r[0]) + "-" + fmt_addr(r[1])


def build_audit(plan, host_rows):
    subs = []
    for rs in plan["subnets"]:
        pfx = parse_prefix(rs["prefix"])
        gw = parse_addr(rs["gateway"])
        assert contains(pfx, gw), rs
        reserved = []
        for rr in rs.get("reserved", []):
            st, en = parse_addr(rr["start"]), parse_addr(rr["end"])
            assert st <= en
            reserved.append((st, en))
        subs.append({"name": rs["name"], "pfx": pfx, "gw": gw, "reserved": reserved})
    subs.sort(key=lambda s: (s["pfx"][0], s["pfx"][1]))

    hosts = [{"mac": macs_normalize(r["mac"]), "addr": parse_addr(r["address"]),
              "slaac": r["mode"] == "slaac"} for r in host_rows]

    defects = []
    for i in range(len(subs)):
        for j in range(i + 1, len(subs)):
            if overlaps(subs[i]["pfx"], subs[j]["pfx"]):
                defects.append(("prefix-overlap", subs[i]["name"],
                                pfx_str(subs[i]["pfx"]) + " and " + pfx_str(subs[j]["pfx"])))
        for r in subs[i]["reserved"]:
            if not contains(subs[i]["pfx"], r[0]) or not contains(subs[i]["pfx"], r[1]):
                defects.append(("reserved-outside", subs[i]["name"], rng_str(r)))
    defects.sort(key=lambda d: (d[0], d[1], d[2]))

    def subnet_of(a):
        for k, s in enumerate(subs):
            if contains(s["pfx"], a):
                return k
        return -1

    counts = [0] * len(subs)
    by_addr = {}
    for h in hosts:
        by_addr.setdefault(h["addr"], []).append(h["mac"])

    findings = []
    for addr, holders in by_addr.items():
        if len(holders) >= 2:
            sh = sorted(holders)
            findings.append(("duplicate-address", addr, sh[0], "held by " + " and ".join(sh)))

    for h in hosts:
        k = subnet_of(h["addr"])
        if k < 0:
            findings.append(("foreign-address", h["addr"], h["mac"],
                             "no subnet in the plan covers this address"))
            continue
        counts[k] += 1
        s = subs[k]
        if h["addr"] == s["pfx"][0]:
            findings.append(("anycast-squat", h["addr"], h["mac"],
                             "subnet-router anycast of " + pfx_str(s["pfx"])))
        for r in s["reserved"]:
            if r[0] <= h["addr"] <= r[1]:
                findings.append(("reserved-hit", h["addr"], h["mac"],
                                 "inside reserved block " + rng_str(r)))
                break
        if h["slaac"]:
            want = slaac(s["pfx"], h["mac"])
            if h["addr"] != want:
                findings.append(("eui64-mismatch", h["addr"], h["mac"],
                                 h["mac"] + " in " + pfx_str(s["pfx"]) + " forms " + fmt_addr(want)))

    findings.sort(key=lambda f: (f[0], f[1], f[2]))
    return {
        "site": plan["site"],
        "subnets": [{"name": s["name"], "prefix": pfx_str(s["pfx"]),
                     "router_anycast": fmt_addr(s["pfx"][0]), "hosts": counts[k]}
                    for k, s in enumerate(subs)],
        "plan_defects": [{"type": t, "subnet": sn, "detail": d} for (t, sn, d) in defects],
        "conflicts": [{"type": t, "address": fmt_addr(a), "mac": m, "detail": d}
                      for (t, a, m, d) in findings],
        "counters": {"subnets": len(subs), "hosts": len(hosts),
                     "plan_defects": len(defects), "conflicts": len(findings)},
    }


# --------------------------------------------------------------------------
# Running the tool.
# --------------------------------------------------------------------------
def write_data(tmp_path, plan, rows):
    p = tmp_path / "plan.json"
    h = tmp_path / "hosts.csv"
    p.write_text(json.dumps(plan))
    lines = ["name,mac,address,mode"]
    for i, r in enumerate(rows):
        lines.append(f"h{i},{r['mac']},{r['address']},{r['mode']}")
    h.write_text("\n".join(lines) + "\n")
    return p, h


def run_audit(plan_path, hosts_path, out_path, expect=0):
    res = subprocess.run(
        [BIN, "audit", "-plan", str(plan_path), "-hosts", str(hosts_path), "-out", str(out_path)],
        capture_output=True, text=True, timeout=60, check=False)
    assert res.returncode == expect, f"exit {res.returncode}, stderr:\n{res.stderr}"
    return res


def audited(tmp_path, plan, rows):
    """Run the tool on a plan and sheet and return (published, reference)."""
    p, h = write_data(tmp_path, plan, rows)
    out = tmp_path / "audit.json"
    run_audit(p, h, out)
    return json.loads(out.read_text()), build_audit(plan, rows)


def load_shipped():
    plan = json.loads((DATA / "plan.json").read_text())
    with open(DATA / "hosts.csv") as f:
        rows = list(csv.DictReader(f))
    return plan, rows


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    out = tmp_path_factory.mktemp("audit") / "audit.json"
    run_audit(DATA / "plan.json", DATA / "hosts.csv", out)
    return json.loads(out.read_text())


@pytest.fixture(scope="module")
def reference():
    plan, rows = load_shipped()
    return build_audit(plan, rows)


# --------------------------------------------------------------------------
# The shipped audit.
# --------------------------------------------------------------------------
class TestShippedData:
    def test_inputs_are_untouched(self):
        for name, want in PINS.items():
            got = hashlib.sha256((DATA / name).read_bytes()).hexdigest()
            assert got == want, f"{name} was modified"

    def test_audit_is_published(self):
        assert (OUT / "audit.json").is_file(), "/output/audit.json is missing"

    def test_published_matches_a_fresh_run(self, fresh):
        assert json.loads((OUT / "audit.json").read_text()) == fresh

    def test_rerun_is_byte_identical(self, tmp_path):
        a = tmp_path / "a.json"
        b = tmp_path / "b.json"
        run_audit(DATA / "plan.json", DATA / "hosts.csv", a)
        run_audit(DATA / "plan.json", DATA / "hosts.csv", b)
        assert a.read_bytes() == b.read_bytes()

    def test_matches_reference(self, fresh, reference):
        assert fresh == reference


# --------------------------------------------------------------------------
# One discriminating case per documented rule.
# --------------------------------------------------------------------------
GW = "2001:db8:1::1"


def one_subnet(prefix, gateway, reserved=None):
    s = {"name": "net", "prefix": prefix, "gateway": gateway}
    if reserved:
        s["reserved"] = reserved
    return {"site": "t", "subnets": [s]}


class TestEUI64:
    def test_correct_slaac_address_is_not_flagged(self, tmp_path):
        # aa:bb:cc:dd:ee:ff forms interface id a8bb:ccff:fedd:eeff (0x02 flipped).
        plan = one_subnet("2001:db8:7::/64", "2001:db8:7::1")
        rows = [{"mac": "aa:bb:cc:dd:ee:ff", "address": "2001:db8:7:0:a8bb:ccff:fedd:eeff", "mode": "slaac"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        assert not any(c["type"] == "eui64-mismatch" for c in got["conflicts"])

    def test_wrong_slaac_address_is_flagged(self, tmp_path):
        plan = one_subnet("2001:db8:7::/64", "2001:db8:7::1")
        rows = [{"mac": "aa:bb:cc:dd:ee:ff", "address": "2001:db8:7::abcd", "mode": "slaac"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        m = next(c for c in got["conflicts"] if c["type"] == "eui64-mismatch")
        assert m["detail"].endswith("2001:db8:7:0:a8bb:ccff:fedd:eeff")


class TestCanonicalForm:
    def test_longest_zero_run_is_compressed(self, tmp_path):
        # A foreign address with a short run then a longer run; the longer wins.
        plan = one_subnet("fd00::/64", "fd00::1")
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:0:0:1:0:0:0", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        f = next(c for c in got["conflicts"] if c["type"] == "foreign-address")
        assert f["address"] == "2001:db8:0:0:1::"


class TestLongPrefix:
    def test_slash127_excludes_addresses_by_low_bits(self, tmp_path):
        plan = one_subnet("2001:db8:1::/127", "2001:db8:1::1")
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:1::1", "mode": "static"},
                {"mac": "aa:bb:cc:00:00:02", "address": "2001:db8:1::3", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        assert got["subnets"][0]["hosts"] == 1
        assert any(c["type"] == "foreign-address" and c["address"] == "2001:db8:1::3"
                   for c in got["conflicts"])


class TestAnycast:
    def test_all_zero_interface_id_is_squat(self, tmp_path):
        plan = one_subnet("2001:db8:5::/64", "2001:db8:5::1")
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:5::", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        assert any(c["type"] == "anycast-squat" for c in got["conflicts"])


class TestSubnetOrder:
    def test_first_covering_subnet_in_numeric_order(self, tmp_path):
        plan = {"site": "t", "subnets": [
            {"name": "outer", "prefix": "2001:db8::/32", "gateway": "2001:db8::1"},
            {"name": "inner", "prefix": "2001:db8:1::/64", "gateway": "2001:db8:1::1"}]}
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:1::9", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        counts = {s["name"]: s["hosts"] for s in got["subnets"]}
        assert counts["outer"] == 1 and counts["inner"] == 0


class TestDottedMac:
    def test_dotted_layout_is_canonicalised(self, tmp_path):
        plan = one_subnet("2001:db8:1::/64", "2001:db8:1::1")
        rows = [{"mac": "aabb.ccdd.eeff", "address": "2001:db8:9::1", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        f = next(c for c in got["conflicts"] if c["type"] == "foreign-address")
        assert f["mac"] == "aa:bb:cc:dd:ee:ff"


class TestReservedInclusive:
    def test_last_address_of_a_reserved_block_is_inside(self, tmp_path):
        plan = one_subnet("2001:db8:6::/64", "2001:db8:6::1",
                          reserved=[{"start": "2001:db8:6::10", "end": "2001:db8:6::1f"}])
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:6::1f", "mode": "static"}]
        got, want = audited(tmp_path, plan, rows)
        assert got == want
        assert any(c["type"] == "reserved-hit" for c in got["conflicts"])


class TestDataErrors:
    def base_rows(self):
        return [{"mac": "aa:bb:cc:00:00:01", "address": "2001:db8:1::5", "mode": "static"}]

    def test_off_boundary_prefix(self, tmp_path):
        plan = one_subnet("2001:db8:1::1/64", "2001:db8:1::1")
        p, h = write_data(tmp_path, plan, self.base_rows())
        run_audit(p, h, tmp_path / "o.json", expect=1)
        assert not (tmp_path / "o.json").exists()

    def test_gateway_outside_subnet(self, tmp_path):
        plan = one_subnet("2001:db8:1::/64", "2001:db8:2::1")
        p, h = write_data(tmp_path, plan, self.base_rows())
        run_audit(p, h, tmp_path / "o.json", expect=1)

    def test_backwards_reserved(self, tmp_path):
        plan = one_subnet("2001:db8:1::/64", "2001:db8:1::1",
                          reserved=[{"start": "2001:db8:1::20", "end": "2001:db8:1::10"}])
        p, h = write_data(tmp_path, plan, self.base_rows())
        run_audit(p, h, tmp_path / "o.json", expect=1)

    def test_bad_hardware_address(self, tmp_path):
        plan = one_subnet("2001:db8:1::/64", "2001:db8:1::1")
        rows = [{"mac": "zz:zz:zz:zz:zz:zz", "address": "2001:db8:1::5", "mode": "static"}]
        p, h = write_data(tmp_path, plan, rows)
        run_audit(p, h, tmp_path / "o.json", expect=1)

    def test_bad_address(self, tmp_path):
        plan = one_subnet("2001:db8:1::/64", "2001:db8:1::1")
        rows = [{"mac": "aa:bb:cc:00:00:01", "address": "2001::db8::1", "mode": "static"}]
        p, h = write_data(tmp_path, plan, rows)
        run_audit(p, h, tmp_path / "o.json", expect=1)


# --------------------------------------------------------------------------
# Randomised parity against the reference.
# --------------------------------------------------------------------------
def random_case(rng):
    subnets, his = [], set()
    for k in range(rng.randint(1, 3)):
        hi = (0x2001_0DB8 << 32) | rng.randrange(1 << 16)
        while hi in his:
            hi = (0x2001_0DB8 << 32) | rng.randrange(1 << 16)
        his.add(hi)
        base = fmt_addr(hi << 64)
        sub = {"name": f"n{k}", "prefix": base + "/64", "gateway": fmt_addr((hi << 64) | 1)}
        if rng.random() < 0.5:
            s = rng.randrange(2, 0x100)
            sub["reserved"] = [{"start": fmt_addr((hi << 64) | s),
                                "end": fmt_addr((hi << 64) | (s + rng.randrange(0x40)))}]
        subnets.append(sub)
    plan = {"site": "r", "subnets": subnets}
    rows = []
    hilist = list(his)
    for _ in range(rng.randint(0, 6)):
        hi = rng.choice(hilist) if hilist and rng.random() < 0.8 else (0x2001_0DB8 << 32) | rng.randrange(1 << 16)
        lo = rng.choice([0, 1, 0x50, 0xff, 0x2000, rng.randrange(1 << 32)])
        mode = "slaac" if rng.random() < 0.3 else "static"
        rows.append({"mac": ":".join(f"{rng.randrange(256):02x}" for _ in range(6)),
                     "address": fmt_addr((hi << 64) | lo), "mode": mode})
    return plan, rows


class TestReferenceParity:
    def test_matches_reference_on_random_cases(self, tmp_path):
        for seed in range(25):
            rng = random.Random(1000 + seed)
            plan, rows = random_case(rng)
            got, want = audited(tmp_path, plan, rows)
            assert got == want, f"seed {seed}"


def test_bin_exists():
    assert os.path.exists(BIN), "ip6plan was not built"
