/// Normalize sparse pairs for deterministic checksum comparisons.
pub fn canonical_pair_order(mut pairs: Vec<(usize, f64)>) -> Vec<(usize, f64)> {
    pairs.sort_by(|left, right| left.0.cmp(&right.0));
    pairs
}
