/// CRC-32 lookup table and computation.
///
/// Uses a 256-entry precomputed table for fast byte-at-a-time
/// CRC calculation. The table is built from the generator polynomial
/// at startup.
///
/// Reference: IEEE 802.3, Section 3.2.9 — Frame Check Sequence field.

/// Standard CRC-32 generator polynomial (IEEE 802.3), bit-reversed.
/// Normal form: 0x04C11DB7. Used by Ethernet, PKZIP, gzip, PNG.
const POLYNOMIAL: u32 = 0xEDB8_8320;

const INIT_VALUE: u32 = 0xFFFF_FFFF;
const FINAL_XOR: u32 = 0xFFFF_FFFF;

/// Build the 256-entry lookup table for the given polynomial.
pub fn make_table(poly: u32) -> [u32; 256] {
    let mut table = [0u32; 256];
    for i in 0..256u32 {
        let mut crc = i;
        for _ in 0..8 {
            if crc & 1 != 0 {
                crc = (crc >> 1) ^ poly;
            } else {
                crc >>= 1;
            }
        }
        table[i as usize] = crc;
    }
    table
}

/// Compute CRC-32 over a byte slice using the precomputed table.
pub fn compute_checksum(data: &[u8]) -> u32 {
    let table = make_table(POLYNOMIAL);
    let mut crc = INIT_VALUE;
    for &byte in data {
        let index = ((crc ^ byte as u32) & 0xFF) as usize;
        crc = (crc >> 8) ^ table[index];
    }
    crc ^ FINAL_XOR
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn known_value_empty() {
        assert_eq!(compute_checksum(b""), 0x0000_0000);
    }

    #[test]
    fn known_value_abc() {
        // "123456789" is the standard CRC test vector
        let result = compute_checksum(b"123456789");
        assert_eq!(result, 0xCBF4_3926);
    }
}
