/// Result of verifying one archive entry.
#[derive(Debug, Clone)]
pub struct EntryResult {
    pub entry_name: String,
    pub status: Status,
    pub data_length: u32,
    pub stored_checksum: u32,
    pub computed_checksum: u32,
}

/// Pass/fail status for an entry.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Status {
    Pass,
    Fail,
}

impl Status {
    pub fn as_str(&self) -> &'static str {
        match self {
            Status::Pass => "PASS",
            Status::Fail => "FAIL",
        }
    }
}

/// Supported output formats.
#[derive(Debug, Clone, Copy)]
pub enum OutputFormat {
    Json,
    Csv,
}
