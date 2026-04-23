use serde::{Deserialize, Serialize};

/// Global control slot index used throughout the workspace.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash, Ord, PartialOrd, Serialize, Deserialize)]
pub struct SlotIndex(pub usize);

/// Which global slots participate in the reduced control vector.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ControlMask {
    pub ordered_slots: Vec<usize>,
}

impl ControlMask {
    pub fn contains(&self, slot: usize) -> bool {
        self.ordered_slots.binary_search(&slot).is_ok()
    }

    pub fn sorted_unique(mut slots: Vec<usize>) -> Self {
        slots.sort_unstable();
        slots.dedup();
        Self {
            ordered_slots: slots,
        }
    }
}
