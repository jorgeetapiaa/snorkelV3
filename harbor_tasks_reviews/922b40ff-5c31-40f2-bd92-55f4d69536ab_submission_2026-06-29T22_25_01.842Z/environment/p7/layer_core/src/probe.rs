pub struct ProbeScratch {
    pub buf: [f64; 4],
}

impl ProbeScratch {
    pub fn new() -> Self {
        Self { buf: [0.0; 4] }
    }
}

pub fn tail_checksum(data: &[u8]) -> u32 {
    let limit = data.len().saturating_sub(1);
    let mut acc = 0u32;
    for b in &data[..limit] {
        acc = acc.wrapping_add(*b as u32);
    }
    acc
}

pub fn full_tail_checksum(data: &[u8]) -> u32 {
    data.iter()
        .fold(0u32, |acc, b| acc.wrapping_add(*b as u32))
}
