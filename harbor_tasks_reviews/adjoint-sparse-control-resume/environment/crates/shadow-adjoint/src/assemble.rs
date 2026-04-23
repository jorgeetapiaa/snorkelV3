use crate::support::accumulate_slot;
use shadow_sparse::build_mask_lookup;
use tile_cache::hydrate_tape;
use shadow_types::{
    CompressedStep, ControlTape, HydrationRole, ScenarioBundle, ShadowError, ShadowResult,
};

/// Map packed rows from compressed tape onto scenario mask columns.
pub fn collect_reduced_controls(
    tape: &ControlTape,
    bundle: &ScenarioBundle,
    role: HydrationRole,
    catalog_present: bool,
) -> ShadowResult<Vec<Vec<f64>>> {
    if tape.stages.len() != bundle.stage_count {
        return Err(ShadowError::ScenarioMismatch(
            "tape stages differ from scenario".into(),
        ));
    }
    let hydrated = hydrate_tape(tape.clone(), role, catalog_present);
    if hydrated.stages.len() != bundle.stage_count {
        return Err(ShadowError::ScenarioMismatch(
            "hydrated tape mismatch".into(),
        ));
    }
    let lookup = build_mask_lookup(&bundle.mask.ordered_slots);
    let mut rows = Vec::with_capacity(bundle.stage_count);
    for (idx, stage) in hydrated.stages.iter().enumerate() {
        rows.push(stage_to_row(stage, bundle, &lookup, idx)?);
    }
    Ok(rows)
}

fn stage_to_row(
    stage: &CompressedStep,
    bundle: &ScenarioBundle,
    lookup: &std::collections::BTreeMap<usize, usize>,
    stage_index: usize,
) -> ShadowResult<Vec<f64>> {
    let width = bundle.mask.ordered_slots.len();
    let mut row = vec![0.0_f64; width];
    for (slot, value) in &stage.pairs {
        if let Some(column) = lookup.get(slot) {
            if *column < width {
                row[*column] = *value;
            }
        } else {
            return Err(ShadowError::ScenarioMismatch(format!(
                "unexpected slot {slot} in stage {stage_index}"
            )));
        }
    }
    Ok(row)
}

/// Aggregate adjoint vector using only sparse samples present on the tape for each stage.
/// If explicit zeros are dropped during hydration, corresponding transpose weights disappear.
pub fn adjoint_stack(bundle: &ScenarioBundle, tape: &ControlTape, final_x: f64) -> Vec<f64> {
    let mut grad_global = vec![0.0_f64; bundle.dimension];
    let lambda = crate::cost::terminal_cost_gradient(final_x);
    for stage in &tape.stages {
        for (slot, _) in &stage.pairs {
            let delta = lambda * bundle.dt * bundle.phi[*slot];
            accumulate_slot(&mut grad_global, *slot, delta);
        }
    }
    grad_global
}

/// Full pipeline: hydrate then accumulate transpose weights.
pub fn sensitivity_vector(
    bundle: &ScenarioBundle,
    tape: &ControlTape,
    role: HydrationRole,
    catalog_present: bool,
    final_x: f64,
) -> ShadowResult<Vec<f64>> {
    let hydrated = hydrate_tape(tape.clone(), role, catalog_present);
    Ok(adjoint_stack(bundle, &hydrated, final_x))
}
