use std::fmt;
use std::io;

#[derive(Debug)]
pub enum VerifyError {
    Io(io::Error),
    InvalidMagic([u8; 4]),
    UnsupportedVersion(u16),
    UnexpectedEof(String),
    InvalidUtf8(String),
}

impl fmt::Display for VerifyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            VerifyError::Io(e) => write!(f, "I/O error: {}", e),
            VerifyError::InvalidMagic(m) => {
                write!(f, "invalid archive magic: {:?}", m)
            }
            VerifyError::UnsupportedVersion(v) => {
                write!(f, "unsupported archive version: {}", v)
            }
            VerifyError::UnexpectedEof(ctx) => {
                write!(f, "unexpected end of file while reading {}", ctx)
            }
            VerifyError::InvalidUtf8(ctx) => {
                write!(f, "invalid UTF-8 in {}", ctx)
            }
        }
    }
}

impl std::error::Error for VerifyError {}

impl From<io::Error> for VerifyError {
    fn from(e: io::Error) -> Self {
        VerifyError::Io(e)
    }
}
