use std::collections::BTreeMap;

/// Build reverse lookup slot -> mask column index for Jacobian sizing.
pub fn build_mask_lookup(mask_slots: &[usize]) -> BTreeMap<usize, usize> {
    mask_slots
        .iter()
        .enumerate()
        .map(|(column, slot)| (*slot, column))
        .collect()
}
