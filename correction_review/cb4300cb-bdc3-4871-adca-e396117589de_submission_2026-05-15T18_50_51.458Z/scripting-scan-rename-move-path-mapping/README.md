## Test Failed: Behavior In Task Description

Test description: Whether all behavior checked in the test script is described in the task instruction

## Reason for failure

test_exif_fallback_status creates a file without EXIF data but with a valid mtime, then asserts it must have 'exif_fallback' status. The instruction explicitly states that files processed via mtime fallback (EXIF unavailable but mtime available) must have 'moved' status and be placed in the YYYY/MM/DD directory structure. The test therefore enforces behavior that directly contradicts the documented specification for this scenario.
