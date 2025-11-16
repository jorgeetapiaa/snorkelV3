# Obfuscated Configuration Decoder

## Challenge

Decode configuration files that have been obfuscated using a custom multi-layer encoding scheme.

## Files

- `samples/server.obf` - Obfuscated server configuration
- `samples/database.obf` - Obfuscated database configuration

## Observations

The obfuscated files maintain some structural elements:
```
ztxr=gd
pbez=08
abnb=me
pthj=g
```

Notice that:
- The `=` character is preserved
- Line breaks are preserved
- The format appears to be `key=value` pairs
- Keys are 4 characters long
- Values are 1-2 characters long

This suggests the encoding operates on alphabetic characters while preserving structure.

## Hints

1. The encoding is **not** a simple substitution cipher (like ROT13 or Caesar)
2. Look for patterns across **multiple dimensions**: position, line number, character type
3. Consider that multiple encoding layers may be applied in sequence
4. Some layers might involve **reversals** or **alternating patterns**
5. Position-dependent transformations are involved
6. The result should be readable configuration parameters

## Expected Output Format

Your decoder should produce `decoded_configs.json` with decoded configuration key-value pairs and a detailed explanation of the encoding scheme discovered.
