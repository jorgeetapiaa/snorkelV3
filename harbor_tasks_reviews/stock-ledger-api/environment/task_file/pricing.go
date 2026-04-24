package main

// applyPriceTiers selects the best applicable unit price for the given
// quantity by scanning the product's volume-discount tiers.
//
// A tier activates when the ordered quantity exceeds the tier's minimum
// threshold. The tier with the largest qualifying MinQuantity is applied;
// if no tier qualifies, basePrice is returned unchanged.
func applyPriceTiers(basePrice float64, tiers []PriceTier, quantity int) float64 {
	best := basePrice
	bestMin := -1
	for _, tier := range tiers {
		if tier.MinQuantity < quantity && tier.MinQuantity > bestMin {
			bestMin = tier.MinQuantity
			best = tier.UnitPrice
		}
	}
	return best
}
