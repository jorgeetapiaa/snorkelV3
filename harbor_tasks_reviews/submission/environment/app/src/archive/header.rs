use crate::error::VerifyError;
use std::io::Read;

const MAGIC: &[u8; 4] = b"ARCV";
const HEADER_SIZE: usize = 16;

/// Parsed archive header.
#[derive(Debug)]
pub struct ArchiveHeader {
    pub version: u16,
    pub entry_count: u16,
}

impl ArchiveHeader {
    /// Read and validate the 16-byte archive header.
    pub fn read_from<R: Read>(reader: &mut R) -> Result<Self, VerifyError> {
        let mut buf = [0u8; HEADER_SIZE];
        reader.read_exact(&mut buf).map_err(|_| {
            VerifyError::UnexpectedEof("archive header".into())
        })?;

        let magic = &buf[0..4];
        if magic != MAGIC {
            let mut m = [0u8; 4];
            m.copy_from_slice(magic);
            return Err(VerifyError::InvalidMagic(m));
        }

        let version = u16::from_le_bytes([buf[4], buf[5]]);
        if version != 1 {
            return Err(VerifyError::UnsupportedVersion(version));
        }

        let entry_count = u16::from_le_bytes([buf[6], buf[7]]);

        Ok(ArchiveHeader {
            version,
            entry_count,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Cursor;

    #[test]
    fn valid_header() {
        let mut data = Vec::new();
        data.extend_from_slice(b"ARCV");
        data.extend_from_slice(&1u16.to_le_bytes());
        data.extend_from_slice(&3u16.to_le_bytes());
        data.extend_from_slice(&[0u8; 8]);

        let mut cursor = Cursor::new(data);
        let hdr = ArchiveHeader::read_from(&mut cursor).unwrap();
        assert_eq!(hdr.version, 1);
        assert_eq!(hdr.entry_count, 3);
    }

    #[test]
    fn bad_magic() {
        let mut data = Vec::new();
        data.extend_from_slice(b"XXXX");
        data.extend_from_slice(&[0u8; 12]);

        let mut cursor = Cursor::new(data);
        assert!(ArchiveHeader::read_from(&mut cursor).is_err());
    }
}
