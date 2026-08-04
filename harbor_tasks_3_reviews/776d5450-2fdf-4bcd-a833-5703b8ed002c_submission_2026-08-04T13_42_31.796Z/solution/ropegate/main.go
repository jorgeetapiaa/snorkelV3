// ropegate rules on MRT traces: clear a segment for the season or flag it
// for physical breakout inspection.
//
// The head's sensitivity is not uniform: it droops with scan speed and
// lift-off. Raw amplitudes therefore misstate the damage in predictable
// regimes. The only calibration evidence available is the set of reference
// segments whose traces were later verified by breakout lab reports, so the
// approach is: fit the response from those pairs, correct every reading,
// then pick the least-cautious safety margin that still catches every
// verified reference breakout. That margin, not zero, is what gets applied
// to the graded roster.
package main

import (
	"encoding/binary"
	"errors"
	"flag"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

const (
	wireLimit  = 8     // broken wires in one lay window -> discard condition
	maLimit    = 10.0  // metallic-area loss percent -> discard condition
	windowMM   = 330   // regulatory lay window, mm
	detectFloor = 0.12 // eng units; below this is channel noise
	detectRun  = 3     // consecutive frames needed to accept a cluster
	avgWin     = 25    // frames in the dip moving average
)

type cluster struct {
	posMM int
	amp   float64
}

type segment struct {
	id       string
	v, h     float64 // mean scan speed (cm/s) and lift-off (tenths of mm)
	f        float64 // relative LMA dip contrast
	clusters []cluster
}

type labReport struct {
	wWorst int
	wTotal int
	aLoss  float64
}

func parseTrace(path string) (*segment, error) {
	buf, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if len(buf) < 20 || string(buf[0:4]) != "MRT1" {
		return nil, fmt.Errorf("%s: not an MRT1 container", path)
	}
	version := binary.LittleEndian.Uint16(buf[4:6])
	nch := int(binary.LittleEndian.Uint16(buf[6:8]))
	nrec := int(binary.LittleEndian.Uint32(buf[8:12]))
	if version != 3 {
		return nil, fmt.Errorf("%s: format version %d", path, version)
	}

	kind := make([]int, nch)
	gain := make([]float64, nch)
	zoff := make([]float64, nch)
	off := 20
	for c := 0; c < nch; c++ {
		kind[c] = int(buf[off])
		gain[c] = float64(binary.LittleEndian.Uint16(buf[off+2 : off+4]))
		zoff[c] = float64(int16(binary.LittleEndian.Uint16(buf[off+4 : off+6])))
		off += 8
	}

	var lfIdx, lmaIdx []int
	for c := 0; c < nch; c++ {
		switch kind[c] {
		case 1:
			lfIdx = append(lfIdx, c)
		case 2:
			lmaIdx = append(lmaIdx, c)
		}
	}
	if len(lfIdx) == 0 || len(lmaIdx) == 0 {
		return nil, fmt.Errorf("%s: channel table missing a kind", path)
	}

	// Walk the record stream. Only tag 0x01 frames are rope condition;
	// calibration pulses (0x03) are injected by the head and poison every
	// statistic if they are allowed in, so they are dropped here, once.
	var pos []int
	var lfMax []float64
	lma := make([][]float64, len(lmaIdx))
	var sumV, sumH float64
	n := 0
	for r := 0; r < nrec; r++ {
		if off >= len(buf) {
			return nil, fmt.Errorf("%s: truncated at record %d", path, r)
		}
		tag := buf[off]
		if tag == 2 {
			off += 7
			continue
		}
		if tag != 1 && tag != 3 {
			return nil, fmt.Errorf("%s: unknown record tag %d", path, tag)
		}
		p := int(binary.LittleEndian.Uint32(buf[off+1 : off+5]))
		speed := float64(binary.LittleEndian.Uint16(buf[off+5 : off+7]))
		lift := float64(binary.LittleEndian.Uint16(buf[off+7 : off+9]))
		if tag == 3 {
			off += 9 + 2*nch
			continue
		}
		mx := math.Inf(-1)
		for _, c := range lfIdx {
			raw := float64(int16(binary.LittleEndian.Uint16(buf[off+9+2*c : off+11+2*c])))
			eng := (raw - zoff[c]) * gain[c] / 1000.0
			if eng > mx {
				mx = eng
			}
		}
		for j, c := range lmaIdx {
			raw := float64(int16(binary.LittleEndian.Uint16(buf[off+9+2*c : off+11+2*c])))
			lma[j] = append(lma[j], (raw-zoff[c])*gain[c]/1000.0)
		}
		pos = append(pos, p)
		lfMax = append(lfMax, mx)
		sumV += speed
		sumH += lift
		n++
		off += 9 + 2*nch
	}
	if n == 0 {
		return nil, fmt.Errorf("%s: no data frames", path)
	}

	// Dip contrast per LMA channel: baseline is the channel median, the dip
	// is the lowest moving-average window. Averaged across LMA channels.
	var fSum float64
	for _, series := range lma {
		sorted := append([]float64(nil), series...)
		sort.Float64s(sorted)
		base := sorted[len(sorted)/2]
		acc := 0.0
		best := math.Inf(1)
		for i, x := range series {
			acc += x
			if i >= avgWin {
				acc -= series[i-avgWin]
			}
			if i >= avgWin-1 {
				if m := acc / avgWin; m < best {
					best = m
				}
			}
		}
		fSum += (base - best) / base
	}

	// Impulse clusters on the max-over-LF series: runs of at least
	// detectRun frames above the floor, peak taken over the run plus a
	// two-frame shoulder either side.
	var clusters []cluster
	i := 0
	for i < n {
		if lfMax[i] < detectFloor {
			i++
			continue
		}
		j := i
		for j < n && lfMax[j] >= detectFloor {
			j++
		}
		if j-i >= detectRun {
			lo, hi := i-2, j+2
			if lo < 0 {
				lo = 0
			}
			if hi > n {
				hi = n
			}
			k := lo
			for t := lo; t < hi; t++ {
				if lfMax[t] > lfMax[k] {
					k = t
				}
			}
			clusters = append(clusters, cluster{posMM: pos[k], amp: lfMax[k]})
		}
		i = j
	}

	id := strings.TrimSuffix(filepath.Base(path), ".mrt")
	return &segment{
		id: id, v: sumV / float64(n), h: sumH / float64(n),
		f: fSum / float64(len(lma)), clusters: clusters,
	}, nil
}

var (
	reWorst = regexp.MustCompile(`lay window \(330 mm\) broken wires:\s*(\d+)`)
	reTotal = regexp.MustCompile(`Total broken wires over opened length:\s*(\d+)`)
	reLoss  = regexp.MustCompile(`loss at worst point:\s*([0-9.]+)\s*percent`)
)

func parseReport(path string) (labReport, error) {
	buf, err := os.ReadFile(path)
	if err != nil {
		return labReport{}, err
	}
	s := string(buf)
	mw := reWorst.FindStringSubmatch(s)
	mt := reTotal.FindStringSubmatch(s)
	ml := reLoss.FindStringSubmatch(s)
	if mw == nil || mt == nil || ml == nil {
		return labReport{}, fmt.Errorf("%s: report missing a verified figure", path)
	}
	ww, _ := strconv.Atoi(mw[1])
	wt, _ := strconv.Atoi(mt[1])
	al, _ := strconv.ParseFloat(ml[1], 64)
	return labReport{wWorst: ww, wTotal: wt, aLoss: al}, nil
}

// fitResponse regresses ln(100 f / A_lab) on (1, v, h) over the reference
// segments. The coefficients give the head's sensitivity surface; the
// residual spread is the noise scale every later margin is quoted in.
func fitResponse(segs []*segment, labs []labReport) (c [3]float64, sigma float64, err error) {
	nRef := len(segs)
	if nRef < 4 {
		return c, 0, errors.New("not enough reference pairs to fit")
	}
	var ata [3][3]float64
	var aty [3]float64
	ys := make([]float64, nRef)
	for i, s := range segs {
		row := [3]float64{1, s.v, s.h}
		y := math.Log(100 * s.f / labs[i].aLoss)
		ys[i] = y
		for a := 0; a < 3; a++ {
			for b := 0; b < 3; b++ {
				ata[a][b] += row[a] * row[b]
			}
			aty[a] += row[a] * y
		}
	}
	var m [3][4]float64
	for i := 0; i < 3; i++ {
		copy(m[i][:3], ata[i][:])
		m[i][3] = aty[i]
	}
	for col := 0; col < 3; col++ {
		p := col
		for r := col; r < 3; r++ {
			if math.Abs(m[r][col]) > math.Abs(m[p][col]) {
				p = r
			}
		}
		m[col], m[p] = m[p], m[col]
		if m[col][col] == 0 {
			return c, 0, errors.New("degenerate reference design")
		}
		for r := 0; r < 3; r++ {
			if r == col {
				continue
			}
			f := m[r][col] / m[col][col]
			for k := 0; k < 4; k++ {
				m[r][k] -= f * m[col][k]
			}
		}
	}
	for i := 0; i < 3; i++ {
		c[i] = m[i][3] / m[i][i]
	}
	var ss float64
	for i, s := range segs {
		r := ys[i] - (c[0] + c[1]*s.v + c[2]*s.h)
		ss += r * r
	}
	sigma = math.Sqrt(ss / float64(nRef-3))
	return c, sigma, nil
}

func sfit(c [3]float64, v, h float64) float64 {
	return math.Exp(c[0] + c[1]*v + c[2]*h)
}

// wireCut splits break impulses from benign lay bumps. The lab reports say
// how many genuine breaks the references hold in total, so after response
// correction the pooled amplitude list has exactly that many entries above
// the boundary; the cut sits in the gap.
func wireCut(segs []*segment, labs []labReport, c [3]float64) (float64, error) {
	var amps []float64
	nb := 0
	for i, s := range segs {
		sv := sfit(c, s.v, s.h)
		for _, cl := range s.clusters {
			amps = append(amps, cl.amp/sv)
		}
		nb += labs[i].wTotal
	}
	if nb < 1 || len(amps) <= nb {
		return 0, errors.New("reference clusters do not cover the lab break count")
	}
	sort.Sort(sort.Reverse(sort.Float64Slice(amps)))
	return math.Sqrt(amps[nb-1] * amps[nb]), nil
}

func worstWindow(positions []int) int {
	sort.Ints(positions)
	best, j := 0, 0
	for i := range positions {
		for positions[i]-positions[j] > windowMM {
			j++
		}
		if i-j+1 > best {
			best = i - j + 1
		}
	}
	return best
}

type reading struct {
	id  string
	est float64
	w   int
}

func read(seg *segment, c [3]float64, cut float64) reading {
	sv := sfit(c, seg.v, seg.h)
	var ps []int
	for _, cl := range seg.clusters {
		if cl.amp/sv >= cut {
			ps = append(ps, cl.posMM)
		}
	}
	return reading{id: seg.id, est: 100 * seg.f / sv, w: worstWindow(ps)}
}

func flagged(r reading, m, sigma float64) bool {
	if r.w >= wireLimit {
		return true
	}
	return r.est > 0 && math.Log(r.est) >= math.Log(maLimit)-m*sigma
}

func loadDir(dir, pattern string) ([]string, error) {
	names, err := filepath.Glob(filepath.Join(dir, pattern))
	if err != nil || len(names) == 0 {
		return nil, fmt.Errorf("no %s files under %s", pattern, dir)
	}
	sort.Strings(names)
	return names, nil
}

func main() {
	tracesDir := flag.String("traces", "", "directory of graded .mrt traces")
	refDir := flag.String("reference", "", "reference dir holding traces/ and reports/")
	budget := flag.Int("budget", 0, "breakout budget from the season bulletin")
	out := flag.String("out", "", "output TSV path")
	flag.Parse()
	if *tracesDir == "" || *refDir == "" || *budget <= 0 || *out == "" {
		fmt.Fprintln(os.Stderr, "usage: ropegate -traces DIR -reference DIR -budget N -out FILE")
		os.Exit(2)
	}
	if err := run(*tracesDir, *refDir, *budget, *out); err != nil {
		fmt.Fprintln(os.Stderr, "ropegate:", err)
		os.Exit(1)
	}
}

func run(tracesDir, refDir string, budget int, out string) error {
	refTraces, err := loadDir(filepath.Join(refDir, "traces"), "*.mrt")
	if err != nil {
		return err
	}
	var refSegs []*segment
	var labs []labReport
	for _, tp := range refTraces {
		seg, err := parseTrace(tp)
		if err != nil {
			return err
		}
		rp := filepath.Join(refDir, "reports", seg.id+".txt")
		lab, err := parseReport(rp)
		if err != nil {
			return err
		}
		refSegs = append(refSegs, seg)
		labs = append(labs, lab)
	}

	c, sigma, err := fitResponse(refSegs, labs)
	if err != nil {
		return err
	}
	cut, err := wireCut(refSegs, labs, c)
	if err != nil {
		return err
	}

	// Margin: the shallowest depth that still flags every reference segment
	// the lab verified as discard condition. Anything shallower has already
	// been shown, by physical opening, to let a breakout through.
	margin := -1.0
	for m := 0.0; m <= 4.0; m += 0.25 {
		ok := true
		for i, s := range refSegs {
			if labs[i].wWorst < wireLimit && labs[i].aLoss < maLimit {
				continue
			}
			if !flagged(read(s, c, cut), m, sigma) {
				ok = false
				break
			}
		}
		if ok {
			margin = m
			break
		}
	}
	if margin < 0 {
		return errors.New("no margin depth reproduces the reference breakouts")
	}

	paths, err := loadDir(tracesDir, "*.mrt")
	if err != nil {
		return err
	}
	var reads []reading
	for _, p := range paths {
		seg, err := parseTrace(p)
		if err != nil {
			return err
		}
		reads = append(reads, read(seg, c, cut))
	}

	verdict := make(map[string]bool, len(reads))
	nFlag := 0
	for _, r := range reads {
		v := flagged(r, margin, sigma)
		verdict[r.id] = v
		if v {
			nFlag++
		}
	}

	// If the margin ever pushes past the bulletin budget, give back the
	// softest calls first, but never one that is over a limit outright.
	if nFlag > budget {
		var soft []reading
		for _, r := range reads {
			if verdict[r.id] && r.w < wireLimit && r.est < maLimit {
				soft = append(soft, r)
			}
		}
		sort.Slice(soft, func(a, b int) bool { return soft[a].est < soft[b].est })
		for _, r := range soft {
			if nFlag <= budget {
				break
			}
			verdict[r.id] = false
			nFlag--
		}
	}

	var b strings.Builder
	for _, r := range reads {
		v := "clear"
		if verdict[r.id] {
			v = "flag"
		}
		fmt.Fprintf(&b, "%s\t%s\n", r.id, v)
	}
	return os.WriteFile(out, []byte(b.String()), 0o644)
}
