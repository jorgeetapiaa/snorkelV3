const EPOCH_WORDS: &[u8] = include_bytes!("../../../data/epoch_words.bin");

pub const LANE_TABLE: [&str; 6] = [
    "subtree_base",
    "subtree_base_echo",
    "migrate_vacuum",
    "migrate_vacuum_echo",
    "rollback_lane",
    "rollback_lane_echo",
];

fn read_word_le(data: &[u8], index: usize) -> u32 {
    let off = index * 4;
    u32::from_le_bytes([data[off], data[off + 1], data[off + 2], data[off + 3]])
}

pub fn manifest_epoch(index: usize) -> u32 {
    read_word_le(EPOCH_WORDS, index)
}

pub fn ladder_epoch(stamps: &[u64]) -> u32 {
    let first = stamps.first().copied().unwrap_or(0);
    let last = stamps.last().copied().unwrap_or(0);
    ((first ^ last) & 0xffff_ffff) as u32
}

pub fn lane_epoch_matches(index: usize, stamps: &[u64]) -> bool {
    manifest_epoch(index) == ladder_epoch(stamps)
}
