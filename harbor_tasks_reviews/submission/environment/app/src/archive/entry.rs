use crate::error::VerifyError;
use std::io::Read;

/// Information about one archive entry after reading.
#[derive(Debug)]
pub struct EntryInfo {
    pub name: String,
    pub data_length: u32,
    pub data: Vec<u8>,
    pub stored_checksum: u32,
}

impl EntryInfo {
    /// Read a single entry from the archive stream.
    ///
    /// Layout:
    ///   name_length: u16 LE
    ///   name: [u8; name_length]
    ///   data_length: u32 LE
    ///   data: [u8; data_length]
    ///   padding: zeroes to next 512-byte boundary
    ///   checksum: u32 BE
    pub fn read_from<R: Read>(reader: &mut R) -> Result<Self, VerifyError> {
        // Read name length
        let mut buf2 = [0u8; 2];
        reader.read_exact(&mut buf2).map_err(|_| {
            VerifyError::UnexpectedEof("entry name length".into())
        })?;
        let name_len = u16::from_le_bytes(buf2) as usize;

        // Read name
        let mut name_buf = vec![0u8; name_len];
        reader.read_exact(&mut name_buf).map_err(|_| {
            VerifyError::UnexpectedEof("entry name".into())
        })?;
        let name = String::from_utf8(name_buf)
            .map_err(|_| VerifyError::InvalidUtf8("entry name".into()))?;

        // Read data length
        let mut buf4 = [0u8; 4];
        reader.read_exact(&mut buf4).map_err(|_| {
            VerifyError::UnexpectedEof("data length".into())
        })?;
        let data_length = u32::from_le_bytes(buf4);

        // Read data
        let mut data = vec![0u8; data_length as usize];
        reader.read_exact(&mut data).map_err(|_| {
            VerifyError::UnexpectedEof("entry data".into())
        })?;

        // Skip padding to 512-byte boundary
        let pad_len = (512 - (data_length as usize % 512)) % 512;
        if pad_len > 0 {
            let mut pad = vec![0u8; pad_len];
            reader.read_exact(&mut pad).map_err(|_| {
                VerifyError::UnexpectedEof("entry padding".into())
            })?;
        }

        // Read stored checksum (big-endian u32)
        let mut crc_buf = [0u8; 4];
        reader.read_exact(&mut crc_buf).map_err(|_| {
            VerifyError::UnexpectedEof("entry checksum".into())
        })?;
        let stored_checksum = u32::from_be_bytes(crc_buf);

        Ok(EntryInfo {
            name,
            data_length,
            data,
            stored_checksum,
        })
    }
}
