use serde::{Deserialize, Serialize};

/// Optional companion file describing semantic zero bookkeeping.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CatalogView {
    pub note: String,
    pub records_explicit_zeros: bool,
}
