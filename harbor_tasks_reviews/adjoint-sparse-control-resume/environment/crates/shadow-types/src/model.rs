/// Discrete time phases used by the toy integrator.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PhaseGrid {
    StageA,
    StageB,
}

/// Static layout describing basis sizing for each scenario.
#[derive(Clone, Debug)]
pub struct SimulationLayout {
    pub dimension: usize,
    pub stage_count: usize,
}
