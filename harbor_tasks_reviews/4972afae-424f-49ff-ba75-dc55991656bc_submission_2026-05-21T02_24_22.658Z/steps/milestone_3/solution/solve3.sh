#!/usr/bin/env bash
set -euo pipefail
mkdir -p /app/output /app/work
cd /app/work

cat > forensics_m3.go <<'GO'
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
)

const (
	nShards         = 16
	nSteps          = 2000
	nKernels        = 8
	prefixSkip      = 200
	zThreshold      = 2.0
	minRun          = 4
	mergeGap        = 3
	contentionCount = 6
	kMin            = 80
	kMax            = 350
	kStep           = 5
	divThreshold    = 0.05
)

type sdf struct {
	residuals [nSteps][nKernels]float64
}

func parseSDF(path string) (*sdf, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if string(raw[0:12]) != "PETAL-SDF\x00\x00\x00" {
		return nil, fmt.Errorf("bad magic in %s", path)
	}
	stride := int(binary.LittleEndian.Uint32(raw[20:24]))
	out := &sdf{}
	off := 32
	for t := 0; t < nSteps; t++ {
		rec := raw[off : off+stride]
		for k := 0; k < nKernels; k++ {
			bits := binary.LittleEndian.Uint32(rec[4+k*4 : 8+k*4])
			out.residuals[t][k] = float64(math.Float32frombits(bits))
		}
		off += stride
	}
	return out, nil
}

func parseFingerprint(path string) ([nSteps]float64, error) {
	var out [nSteps]float64
	f, err := os.Open(path)
	if err != nil {
		return out, err
	}
	defer f.Close()
	scanner := bufio.NewScanner(f)
	scanner.Scan()
	for scanner.Scan() {
		parts := strings.Split(scanner.Text(), ",")
		if len(parts) < 2 {
			continue
		}
		t, _ := strconv.Atoi(parts[0])
		v, _ := strconv.ParseFloat(parts[1], 64)
		if t >= 0 && t < nSteps {
			out[t] = v
		}
	}
	return out, nil
}

func median(xs []float64) float64 {
	cp := append([]float64(nil), xs...)
	sort.Float64s(cp)
	n := len(cp)
	if n%2 == 0 {
		return 0.5 * (cp[n/2-1] + cp[n/2])
	}
	return cp[n/2]
}

func perStepZ(data *sdf) [nSteps][nKernels]float64 {
	var z [nSteps][nKernels]float64
	for k := 0; k < nKernels; k++ {
		col := make([]float64, 0, nSteps-prefixSkip)
		for t := prefixSkip; t < nSteps; t++ {
			col = append(col, data.residuals[t][k])
		}
		med := median(col)
		absdev := make([]float64, len(col))
		for i, v := range col {
			d := v - med
			if d < 0 {
				d = -d
			}
			absdev[i] = d
		}
		mad := median(absdev)
		if mad < 1e-6 {
			mad = 1e-6
		}
		sigma := 1.4826 * mad
		for t := 0; t < nSteps; t++ {
			z[t][k] = (data.residuals[t][k] - med) / sigma
		}
	}
	return z
}

type run struct {
	start, end, kA, kB int
	score              float64
}

func pairRuns(z [nSteps][nKernels]float64) []run {
	var out []run
	nFlag := func(t int) int {
		n := 0
		for k := 0; k < nKernels; k++ {
			if z[t][k] > zThreshold {
				n++
			}
		}
		return n
	}
	for kA := 0; kA < nKernels; kA++ {
		for kB := kA + 1; kB < nKernels; kB++ {
			var raw [][2]int
			start := -1
			for t := prefixSkip; t < nSteps; t++ {
				if nFlag(t) >= contentionCount {
					if start >= 0 {
						raw = append(raw, [2]int{start, t - 1})
						start = -1
					}
					continue
				}
				if z[t][kA] > zThreshold && z[t][kB] > zThreshold {
					if start < 0 {
						start = t
					}
				} else {
					if start >= 0 {
						raw = append(raw, [2]int{start, t - 1})
						start = -1
					}
				}
			}
			if start >= 0 {
				raw = append(raw, [2]int{start, nSteps - 1})
			}
			merged := [][2]int{}
			for _, r := range raw {
				if len(merged) > 0 && r[0]-merged[len(merged)-1][1] <= mergeGap {
					merged[len(merged)-1][1] = r[1]
				} else {
					merged = append(merged, r)
				}
			}
			for _, r := range merged {
				if r[1]-r[0]+1 >= minRun {
					score := 0.0
					for t := r[0]; t <= r[1]; t++ {
						mn := z[t][kA]
						if z[t][kB] < mn {
							mn = z[t][kB]
						}
						score += mn
					}
					out = append(out, run{r[0], r[1], kA, kB, score})
				}
			}
		}
	}
	return out
}

func pickNonOverlap(runs []run) []run {
	sort.Slice(runs, func(i, j int) bool { return runs[i].score > runs[j].score })
	var chosen []run
	for _, r := range runs {
		ok := true
		for _, c := range chosen {
			if !(r.end < c.start || r.start > c.end) {
				ok = false
				break
			}
		}
		if ok {
			chosen = append(chosen, r)
		}
	}
	sort.Slice(chosen, func(i, j int) bool { return chosen[i].start < chosen[j].start })
	return chosen
}

func fpValidates(fp [nSteps]float64, end int) bool {
	lo := end - 30
	if lo < 0 {
		lo = 0
	}
	preSum, preN := 0.0, 0
	for t := lo; t <= end; t++ {
		preSum += fp[t]
		preN++
	}
	pre := preSum / float64(preN)
	for K := kMin; K <= kMax; K += kStep {
		onset := end + K
		if onset+30 >= nSteps {
			continue
		}
		postSum, postN := 0.0, 0
		for t := onset; t < onset+30; t++ {
			postSum += fp[t]
			postN++
		}
		post := postSum / float64(postN)
		if post-pre > divThreshold {
			return true
		}
	}
	return false
}

type event struct {
	shard, start, end, kA, kB int
}

func main() {
	dataRoot := "/app/data"
	var events []event
	for s := 0; s < nShards; s++ {
		sdfPath := filepath.Join(dataRoot, "sdf", fmt.Sprintf("shard_%02d.sdf", s))
		fpPath := filepath.Join(dataRoot, "state_fingerprints", fmt.Sprintf("shard_%02d.csv", s))
		data, err := parseSDF(sdfPath)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
		fp, err := parseFingerprint(fpPath)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
		z := perStepZ(data)
		for _, r := range pickNonOverlap(pairRuns(z)) {
			if fpValidates(fp, r.end) {
				events = append(events, event{s, r.start, r.end, r.kA, r.kB})
			}
		}
	}

	sort.Slice(events, func(i, j int) bool {
		if events[i].shard != events[j].shard {
			return events[i].shard < events[j].shard
		}
		return events[i].start < events[j].start
	})

	pairCount := map[[2]int]int{}
	for _, e := range events {
		pairCount[[2]int{e.kA, e.kB}]++
	}
	type pc struct {
		pair  [2]int
		count int
	}
	var pcs []pc
	for p, c := range pairCount {
		pcs = append(pcs, pc{p, c})
	}
	sort.Slice(pcs, func(i, j int) bool {
		if pcs[i].count != pcs[j].count {
			return pcs[i].count > pcs[j].count
		}
		if pcs[i].pair[0] != pcs[j].pair[0] {
			return pcs[i].pair[0] < pcs[j].pair[0]
		}
		return pcs[i].pair[1] < pcs[j].pair[1]
	})
	var chosen [][2]int
	used := map[int]bool{}
	for _, p := range pcs {
		if used[p.pair[0]] || used[p.pair[1]] {
			continue
		}
		chosen = append(chosen, p.pair)
		used[p.pair[0]] = true
		used[p.pair[1]] = true
	}
	sort.Slice(chosen, func(i, j int) bool { return chosen[i][0] < chosen[j][0] })
	codeOf := map[[2]int]int{}
	for i, p := range chosen {
		codeOf[p] = i
	}
	var cB strings.Builder
	for _, e := range events {
		fmt.Fprintf(&cB, "%d,%d,%d\n", e.shard, e.start, codeOf[[2]int{e.kA, e.kB}])
	}
	cDigest := sha256.Sum256([]byte(cB.String()))

	out := map[string]string{"bundle_c_digest": fmt.Sprintf("%x", cDigest)}
	b, _ := json.Marshal(out)
	_ = os.WriteFile("/app/output/m3.json", b, 0644)
}
GO

go run forensics_m3.go
