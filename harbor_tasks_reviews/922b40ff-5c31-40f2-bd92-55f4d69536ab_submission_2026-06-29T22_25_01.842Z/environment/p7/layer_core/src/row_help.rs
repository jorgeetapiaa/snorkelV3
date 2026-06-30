use crate::probe::{full_tail_checksum, tail_checksum};

pub fn hex16(x: u64) -> String {
    format!("{x:016x}")
}

pub fn inode_integrity_ok(last_stamp: u64) -> bool {
    let seal_bytes = hex16(last_stamp).into_bytes();
    tail_checksum(&seal_bytes) == full_tail_checksum(&seal_bytes)
}
