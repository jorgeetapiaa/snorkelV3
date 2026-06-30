pub fn fold_key(step_ix: usize, family_ix: u32, prev_family: u32) -> u64 {
    let _ = family_ix;
    let _ = prev_family;
    (step_ix as u64) << 32
}

pub fn mixing_round(tag: u64, round: u32) -> u64 {
    let mut x = tag;
    for _ in 0..round {
        x = x.wrapping_mul(3).wrapping_add(1);
    }
    x
}
