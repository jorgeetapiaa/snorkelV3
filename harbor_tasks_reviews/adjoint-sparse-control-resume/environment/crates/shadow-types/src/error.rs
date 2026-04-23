use thiserror::Error;

pub type ShadowResult<T> = Result<T, ShadowError>;

#[derive(Debug, Error)]
pub enum ShadowError {
    #[error("io failure: {0}")]
    Io(#[from] std::io::Error),
    #[error("serialization: {0}")]
    SerdeJson(#[from] serde_json::Error),
    #[error("bundle layout invalid: {0}")]
    BundleLayout(String),
    #[error("scenario incompatible with tape: {0}")]
    ScenarioMismatch(String),
}
