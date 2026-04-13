/// IEEE 802.3 CRC-32 test vectors for validation.
///
/// These are the standard test vectors from the IEEE 802.3 specification.
/// If the CRC implementation produces these values for the given inputs,
/// it is correctly implementing the standard polynomial.

#[allow(dead_code)]
pub const IEEE_TEST_VECTORS: &[(&[u8], u32)] = &[
    // Empty input
    (b"", 0x0000_0000),
    // Standard check value: CRC-32 of "123456789" = 0xCBF43926
    (b"123456789", 0xCBF4_3926),
    // Single byte
    (b"a", 0xE8B7_BE43),
    // Short string
    (b"abc", 0x352441C2),
];
