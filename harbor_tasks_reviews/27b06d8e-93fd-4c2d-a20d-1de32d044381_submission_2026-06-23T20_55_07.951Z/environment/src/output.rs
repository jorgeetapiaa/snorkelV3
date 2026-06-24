use std::fs;
use std::path::Path;
use crate::types::BypassReport;

/// Write the bypass report to JSON.
pub fn write_report(path: &str, report: &BypassReport) {
    let output_dir = Path::new(path).parent().unwrap();
    fs::create_dir_all(output_dir).ok();
    let json = serde_json::to_string_pretty(report).expect("Failed to serialize report");
    fs::write(path, json).expect("Failed to write report");
}
