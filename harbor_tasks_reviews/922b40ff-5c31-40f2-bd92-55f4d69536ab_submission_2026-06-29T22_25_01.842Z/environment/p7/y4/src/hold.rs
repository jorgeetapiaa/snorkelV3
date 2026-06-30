#[derive(Clone, Debug)]
pub struct PackState {
    last_a: u64,
    last_b: u64,
    storage: [[f64; 4]; 3],
    segment_stale: bool,
}

impl PackState {
    pub fn fresh() -> Self {
        Self {
            last_a: u64::MAX,
            last_b: u64::MAX,
            storage: [[0.0; 4]; 3],
            segment_stale: false,
        }
    }

    pub fn segment_stale(&self) -> bool {
        self.segment_stale
    }
}

pub fn merge_pack(
    state: &mut PackState,
    stamp_a: u64,
    stamp_b: u64,
    dim_m: usize,
    incoming: &[[f64; 4]; 3],
) -> [[f64; 4]; 3] {
    let _ = dim_m;
    if state.last_a != stamp_a {
        state.storage = *incoming;
        state.last_a = stamp_a;
        state.last_b = stamp_b;
        state.segment_stale = false;
    } else if state.last_b != stamp_b {
        state.last_b = stamp_b;
        state.segment_stale = true;
    }
    state.storage
}
