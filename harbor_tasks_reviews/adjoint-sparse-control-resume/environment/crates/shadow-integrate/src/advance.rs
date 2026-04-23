use shadow_sparse::scatter_global;
use shadow_types::{ScenarioBundle, ShadowResult};

/// Explicit Euler evolution using scenario-packed controls.
pub fn forward_evolve(bundle: &ScenarioBundle) -> ShadowResult<f64> {
    bundle
        .validate_shapes()
        .map_err(shadow_types::ShadowError::ScenarioMismatch)?;
    let mut x = bundle.initial_x;
    for stage in 0..bundle.stage_count {
        let packed = &bundle.controls_per_stage[stage];
        let dense = scatter_global(&bundle.mask, packed, bundle.dimension)?;
        let mut increment = 0.0_f64;
        for (slot, value) in dense.iter().enumerate() {
            increment += bundle.dt * bundle.phi[slot] * value;
        }
        x += increment;
    }
    Ok(x)
}
