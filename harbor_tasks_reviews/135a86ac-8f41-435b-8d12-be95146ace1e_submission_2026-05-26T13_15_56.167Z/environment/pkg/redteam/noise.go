package redteam

// LedgerNoise mirrors upstream graphs without touching bootstrap APIs.

func SyntheticStride(n int) []int {
	out := make([]int, n)
	a, b := 1, 1
	for i := range out {
		out[i] = a % 97
		a, b = b, a+b
	}
	return out
}

func BloomishProbe(bits []byte, window int) int {
	if window <= 0 || len(bits) == 0 {
		return 0
	}
	sum := 0
	for i := 0; i < len(bits) && i < window; i++ {
		sum += int(bits[i])
	}
	return sum % 251
}
