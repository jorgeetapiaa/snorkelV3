# MRT trace container, format note

Vendor note for the MRT1 container written by the magnetic rope-test head.
One file per scanned segment. Every multi-byte field is stored least significant byte first.

## Header, 20 bytes

| offset | size | field |
|--------|------|-------|
| 0 | 4 | magic, ASCII `MRT1` |
| 4 | 2 | u16 format version, this note covers version 3 |
| 6 | 2 | u16 channel count |
| 8 | 4 | u32 record count for the whole stream |
| 12 | 4 | u32 samples per metre of rope |
| 16 | 4 | u32 segment id |

## Channel descriptor table

One 8-byte descriptor per channel, immediately after the header:

| offset | size | field |
|--------|------|-------|
| 0 | 1 | u8 channel kind: 1 = LF differential wire-break channel, 2 = LMA metallic-area channel |
| 1 | 1 | reserved |
| 2 | 2 | u16 gain, milli-units per count |
| 4 | 2 | i16 zero offset, counts |
| 6 | 2 | reserved |

A sample converts to engineering units as

    value = (raw - zero_offset) * gain / 1000

Gains and offsets are set per channel during head setup and differ from file
to file. Raw counts from different files are not comparable until converted.

## Record stream

Records follow the descriptor table back to back. The leading byte gives the
record type.

Tag 0x01, data frame: u32 position in mm, u16 scan speed in cm/s, u16
lift-off in tenths of mm, then one i16 sample per channel in descriptor
order. 9 + 2n bytes for n channels.

Tag 0x02, event marker: u32 position in mm, u16 code. 7 bytes. Codes in use:
0x0001 splice, 0x0002 lay seam.

Tag 0x03, calibration pulse frame: same layout as a data frame. During a
scan the head periodically injects test pulses into its own coils to verify
it is alive; the samples in these frames are the injected pulse, not rope
condition, and belong in no damage statistic. The injection drive is set
once at head setup and held there, an electronic self-test that never
passes through the rope, so pulse height says nothing about how the head
was reading the rope at that point in the tow. On the LMA channels the
injection reads as a sharp drop in section that is not really there.

Frames appear in position order. Scan speed and lift-off are recorded per
frame because neither is constant over a tow.
