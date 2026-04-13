use std::fs::File;
use std::io::Write;

use crate::error::VerifyError;
use crate::output::format::EntryResult;

/// Write results as a JSON array to the specified file path.
///
/// Each element contains: entry_name, status, data_length,
/// stored_checksum (hex), computed_checksum (hex).
pub fn write_json(results: &[EntryResult], path: &str) -> Result<(), VerifyError> {
    let mut file = File::create(path)?;

    writeln!(file, "[")?;
    for (i, r) in results.iter().enumerate() {
        let comma = if i + 1 < results.len() { "," } else { "" };
        writeln!(
            file,
            "  {{\n    \"entry_name\": \"{}\",\n    \"status\": \"{}\",\n    \"data_length\": {},\n    \"stored_checksum\": \"0x{:08X}\",\n    \"computed_checksum\": \"0x{:08X}\"\n  }}{}",
            escape_json(&r.entry_name),
            r.status.as_str(),
            r.data_length,
            r.stored_checksum,
            r.computed_checksum,
            comma,
        )?;
    }
    writeln!(file, "]")?;
    Ok(())
}

fn escape_json(s: &str) -> String {
    s.replace('\\', "\\\\")
     .replace('"', "\\\"")
     .replace('\n', "\\n")
     .replace('\r', "\\r")
     .replace('\t', "\\t")
}
