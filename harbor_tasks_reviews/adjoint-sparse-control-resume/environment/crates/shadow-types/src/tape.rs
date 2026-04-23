use serde::{Deserialize, Serialize};

/// One timestep worth of sparse samples stored in the bundle.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CompressedStep {
    pub pairs: Vec<(usize, f64)>,
}

/// Full multi-stage tape pulled from disk.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ControlTape {
    pub stages: Vec<CompressedStep>,
}

/// Whether hydration feeds forward playback or sensitivity assembly.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum HydrationRole {
    Playback,
    Sensitivity,
}
