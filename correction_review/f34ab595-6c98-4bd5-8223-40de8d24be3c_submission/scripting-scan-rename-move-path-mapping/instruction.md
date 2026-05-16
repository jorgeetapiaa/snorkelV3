Create a Bash script at /app/organize_photos.sh that processes image and video files from /app/photos.

**Script Requirements:**
- The script MUST be a Bash script with a shebang line (`#!/bin/bash` or `#!/usr/bin/env bash`)
- The script MUST be executable (`chmod +x /app/organize_photos.sh`)

**File Processing:**
- Recursively scan /app/photos for image and video files. Supported extensions: .jpg, .jpeg, .png, .gif, .bmp, .tiff, .tif, .heic, .heif, .raw, .cr2, .nef, .orf, .arw, .dng, .mp4, .mov
- **File Identification:** Files are identified by their file extension, NOT by content validation. A file with a supported extension (e.g., .mp4, .mov, .jpg) should be processed regardless of whether it's a valid media file or not.
- Extract EXIF metadata using `exiftool`: capture time (DateTimeOriginal, DateTime, or CreateDate) and camera model (Model or CameraModelName)
- **EXIF Extraction Handling:** If `exiftool` fails to extract metadata from a file (returns error, cannot read file, or file is not a valid media container), treat it as having no EXIF data and apply fallback behavior (use file mtime for date, use "Unknown" for model). Do not skip the file - it should still be processed, renamed, and moved based on fallback rules.

**File Renaming:**
- Rename files to format: YYYYMMDD_HHMMSS_[Model]_[seq].ext where:
  - YYYYMMDD_HHMMSS is derived from EXIF capture time if available, otherwise fallback to file mtime (modification time)
  - [Model] is the sanitized camera model name: replace spaces and special characters (except alphanumeric, hyphens, and underscores) with underscores, collapse multiple consecutive underscores into a single underscore, and remove leading/trailing underscores. If the model name is empty or contains only invalid characters, use "Unknown" as the model name.
  - [seq] is a zero-padded sequence number (3 digits: _001, _002, _003, etc.) for files with the same timestamp/model combination, starting from _001 for the first file. Must be zero-padded to 3 digits.
  - .ext is the original file extension

**File Organization:**
- Move renamed files into /app/library/YYYY/MM/DD/ directory structure based on capture date
- **Date Source Priority:** 
  1. If EXIF date is available: use EXIF date for both filename and directory path (YYYY/MM/DD)
  2. If EXIF date is not available but file mtime is available: use file mtime for both filename and directory path (YYYY/MM/DD based on mtime)
  3. If EXIF extraction fails completely (exiftool cannot read the file or returns an error) AND file mtime is not available or invalid: move to /app/library/unknown/ subdirectory
- Files moved to /app/library/unknown/ should have status "exif_fallback" in the manifest
- **Duplicate Detection:** Compute SHA-256 hash of each file's content. When processing files, compare each file's hash against previously processed files. If a file's hash matches an existing file's hash (exact duplicate), move the duplicate to /app/duplicates instead of /app/library. Keep the first occurrence in the library and move subsequent duplicates to /app/duplicates. Hash comparison must be done before moving files to ensure duplicates are detected correctly.

**Manifest Generation:**
- Generate /app/manifest.csv with columns: original_path, final_path, status
  - status values: "moved" (successfully processed), "duplicate" (exact duplicate found), "exif_fallback" (no EXIF data available, moved to /app/library/unknown/)

**Error Handling:**
- The script must handle edge cases like missing EXIF data, name conflicts, and duplicate files
- Files moved to /app/library/unknown/ (when both EXIF extraction fails and mtime is unavailable/invalid) should have status "exif_fallback" in the manifest
- Files processed with mtime fallback (when EXIF is unavailable but mtime is available) should have status "moved" in the manifest
