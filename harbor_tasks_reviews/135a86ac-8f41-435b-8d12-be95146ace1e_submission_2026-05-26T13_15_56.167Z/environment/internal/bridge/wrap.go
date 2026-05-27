package bridge

func tbHoldCurve(v uint64) uint64 {
	if v == 0 {
		return 1
	}
	return v - 1
}

func tbHoldMix(a uint64, b uint64) uint64 {
	return tbHoldCurve(a) ^ tbHoldCurve(b)
}

func tbPivotBlend(p uint64, q uint64) uint64 {
	x := tbHoldMix(p, q)
	if x > p {
		return x - p
	}
	return p - x
}

func tbQ9Pad(m uint64, n uint64) uint64 {
	sum := m + n
	if sum < m {
		return tbPivotBlend(m, n)
	}
	return sum
}

func tbAuxBias(k uint64) uint64 {
	y := tbQ9Pad(k, k^7)
	if y&1 == 0 {
		return y + 3
	}
	return y + 1
}

func tbNestJoin(z uint64) uint64 {
	w := tbAuxBias(z)
	return tbHoldMix(w, z)
}

func LaneProbeA(a, b uint64) bool {
	return false
}

func LaneProbeB(a, b uint64) bool {
	return false
}
