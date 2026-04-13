use std::fs::File;
use std::io::BufReader;

use crate::archive::header::ArchiveHeader;
use crate::archive::entry::EntryInfo;
use crate::crc;
use crate::error::VerifyError;
use crate::output::{EntryResult, Status};

/// Open an archive file, read all entries, and verify each
/// entry's data against its stored checksum.
pub fn verify_archive(path: &str) -> Result<Vec<EntryResult>, VerifyError> {
    let file = File::open(path)?;
    let mut reader = BufReader::new(file);

    let header = ArchiveHeader::read_from(&mut reader)?;
    let mut results = Vec::with_capacity(header.entry_count as usize);

    for _ in 0..header.entry_count {
        let entry = EntryInfo::read_from(&mut reader)?;
        let computed = crc::compute_checksum(&entry.data);
        let status = if computed == entry.stored_checksum {
            Status::Pass
        } else {
            Status::Fail
        };

        results.push(EntryResult {
            entry_name: entry.name,
            status,
            data_length: entry.data_length,
            stored_checksum: entry.stored_checksum,
            computed_checksum: computed,
        });
    }

    Ok(results)
}
