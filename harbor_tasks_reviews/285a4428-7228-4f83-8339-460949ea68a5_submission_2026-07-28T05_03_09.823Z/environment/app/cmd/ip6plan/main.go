// ip6plan publishes the site's IPv6 address plan audit.
package main

import (
	"flag"
	"fmt"
	"os"

	"netops/ip6plan/internal/hosts"
	"netops/ip6plan/internal/planfile"
	"netops/ip6plan/internal/report"
)

func fail(err error) {
	fmt.Fprintln(os.Stderr, "ip6plan:", err)
	os.Exit(1)
}

func main() {
	if len(os.Args) < 2 || os.Args[1] != "audit" {
		fmt.Fprintln(os.Stderr, "usage: ip6plan audit [flags]")
		os.Exit(1)
	}
	fs := flag.NewFlagSet("audit", flag.ExitOnError)
	planPath := fs.String("plan", "", "address plan")
	hostsPath := fs.String("hosts", "", "host sheet")
	outPath := fs.String("out", "", "where the audit goes")
	fs.Parse(os.Args[2:])
	if *planPath == "" || *hostsPath == "" || *outPath == "" {
		fmt.Fprintln(os.Stderr, "usage: ip6plan audit -plan P -hosts H -out O")
		os.Exit(1)
	}

	plan, err := planfile.Load(*planPath)
	if err != nil {
		fail(err)
	}
	hs, err := hosts.Load(*hostsPath)
	if err != nil {
		fail(err)
	}
	audit := report.Build(plan, hs)
	if err := report.Write(*outPath, audit); err != nil {
		fail(err)
	}
}
