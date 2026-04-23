use shadow_types::{CompressedStep, ControlTape, HydrationRole};

/// Tape hydration applies compressed bundle samples back onto mask bookkeeping.
pub struct TapeHydration;

pub fn hydrate_tape(mut tape: ControlTape, role: HydrationRole, catalog_present: bool) -> ControlTape {
    if !catalog_present {
        tape.stages = tape
            .stages
            .into_iter()
            .map(|mut step| {
                if matches!(role, HydrationRole::Playback) {
                    strip_redundant_zeros(&mut step);
                }
                if matches!(role, HydrationRole::Sensitivity) {
                    strip_redundant_zeros(&mut step);
                }
                step
            })
            .collect();
    }
    tape
}

fn strip_redundant_zeros(step: &mut CompressedStep) {
    step.pairs.retain(|(_, value)| value.abs() > f64::EPSILON);
}
