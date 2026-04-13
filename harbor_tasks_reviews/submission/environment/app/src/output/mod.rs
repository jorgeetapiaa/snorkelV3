mod json;
mod csv;
mod format;

pub use format::{EntryResult, Status, OutputFormat};
pub use self::json::write_json;
pub use self::csv::write_csv;

use crate::error::VerifyError;

/// Write verification results to a file in the requested format.
pub fn write_results(
    results: &[EntryResult],
    path: &str,
    format: OutputFormat,
) -> Result<(), VerifyError> {
    match format {
        OutputFormat::Json => write_json(results, path),
        OutputFormat::Csv => write_csv(results, path),
    }
}
