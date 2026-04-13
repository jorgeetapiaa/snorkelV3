use std::fs::File;
use std::io::Write;

use crate::error::VerifyError;
use crate::output::format::EntryResult;

/// Write results as CSV to the specified file path.
///
/// Columns: entry_name, status, data_length, stored_checksum, computed_checksum
pub fn write_csv(results: &[EntryResult], path: &str) -> Result<(), VerifyError> {
    let mut file = File::create(path)?;

    writeln!(file, "entry_name,status,data_length,stored_checksum,computed_checksum")?;
    for r in results {
        writeln!(
            file,
            "{},{},{},0x{:08X},0x{:08X}",
            csv_escape(&r.entry_name),
            r.status.as_str(),
            r.data_length,
            r.stored_checksum,
            r.computed_checksum,
        )?;
    }
    Ok(())
}

fn csv_escape(s: &str) -> String {
    if s.contains(',') || s.contains('"') || s.contains('\n') {
        format!("\"{}\"", s.replace('"', "\"\""))
    } else {
        s.to_string()
    }
}
