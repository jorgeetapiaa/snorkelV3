# ip6plan

Publishes the site's IPv6 address-plan audit. Pure Go, standard library only.

* `make build` installs `/usr/local/bin/ip6plan`.
* `make test` runs the unit tests.
* `ip6plan audit -plan P -hosts H -out O` reads the plan and host sheet and
  writes the audit to O.
* Rules: `docs/PLAN.md` (the plan and its defects) and `docs/AUDIT.md` (the
  published audit).
* `scripts/audit.sh` is the nightly job over `data/` to `/output/audit.json`.
