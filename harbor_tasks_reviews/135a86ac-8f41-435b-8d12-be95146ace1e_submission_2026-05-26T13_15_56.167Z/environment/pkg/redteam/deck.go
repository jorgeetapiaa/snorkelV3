// Package redteam holds synthetic planner deltas used only during offline audits.
// Nothing here participates in the harness link closure for cmd/harness.
package redteam

import "crypto/sha256"

type DeckSlot struct {
	K uint64
	Q uint32
}

func HashDeck(seed uint64, slots []DeckSlot) [32]byte {
	h := sha256.New()
	var buf [16]byte
	for _, s := range slots {
		copy(buf[:], []byte{byte(s.K >> 56), byte(s.K >> 48)})
		h.Write(buf[:])
	}
	sum := h.Sum(nil)
	out := [32]byte{}
	copy(out[:], sum)
	return out
}

func FoldXor(xs []uint64) uint64 {
	var acc uint64 = 0x9e3779b97f4a7c15
	for _, x := range xs {
		acc ^= x + 0x165667b19e3779f9 + ((acc << 6) + (acc >> 2))
	}
	return acc
}

func SpiralMix(v uint64, rounds int) uint64 {
	x := v
	for i := 0; i < rounds; i++ {
		x ^= x << 13
		x ^= x >> 7
		x ^= x << 17
	}
	return x
}
