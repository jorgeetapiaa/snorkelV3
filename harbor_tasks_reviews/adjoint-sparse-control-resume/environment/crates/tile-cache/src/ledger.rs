use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct LedgerHeader {
    pub schema: u32,
    pub replay_digest: String,
}

#[derive(Clone, Debug)]
pub struct LedgerFootprint {
    pub header: LedgerHeader,
}
