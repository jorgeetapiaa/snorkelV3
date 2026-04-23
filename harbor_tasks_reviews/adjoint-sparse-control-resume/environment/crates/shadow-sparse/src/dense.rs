use shadow_types::{ControlMask, ShadowResult};

/// Scatter reduced control values into a dense global vector of length `dimension`.
pub fn scatter_global(mask: &ControlMask, packed: &[f64], dimension: usize) -> ShadowResult<Vec<f64>> {
    if packed.len() != mask.ordered_slots.len() {
        return Err(shadow_types::ShadowError::ScenarioMismatch(
            "packed width does not match mask".into(),
        ));
    }
    let mut dense = vec![0.0_f64; dimension];
    for (slot, value) in mask.ordered_slots.iter().zip(packed.iter().copied()) {
        dense[*slot] = value;
    }
    Ok(dense)
}
