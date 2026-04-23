mod constants;
mod error;
mod masks;
mod model;
mod scenario;
mod tape;

pub use constants::WORKSPACE_SCHEMA_VERSION;
pub use error::{ShadowError, ShadowResult};
pub use masks::{ControlMask, SlotIndex};
pub use model::{PhaseGrid, SimulationLayout};
pub use scenario::ScenarioBundle;
pub use tape::{CompressedStep, ControlTape, HydrationRole};
