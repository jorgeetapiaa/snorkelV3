use serde::{Deserialize, Serialize};

use crate::masks::ControlMask;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ScenarioBundle {
    pub scenario_id: String,
    pub dimension: usize,
    pub dt: f64,
    pub stage_count: usize,
    pub phi: Vec<f64>,
    pub initial_x: f64,
    pub mask: ControlMask,
    /// Values for every slot listed in mask.ordered_slots, same ordering.
    pub controls_per_stage: Vec<Vec<f64>>,
}

impl ScenarioBundle {
    pub fn validate_shapes(&self) -> Result<(), String> {
        if self.phi.len() != self.dimension {
            return Err(format!(
                "phi length {} differs from dimension {}",
                self.phi.len(),
                self.dimension
            ));
        }
        let width = self.mask.ordered_slots.len();
        if self.controls_per_stage.len() != self.stage_count {
            return Err("controls_per_stage/stage_count mismatch".into());
        }
        for row in &self.controls_per_stage {
            if row.len() != width {
                return Err("controls row width mismatch mask".into());
            }
        }
        Ok(())
    }
}
