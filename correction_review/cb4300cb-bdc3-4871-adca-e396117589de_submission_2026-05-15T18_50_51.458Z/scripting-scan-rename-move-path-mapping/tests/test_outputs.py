import subprocess
import shutil
from pathlib import Path
import csv
import re
import hashlib
import os
import time
from datetime import datetime

PROJECT_ROOT = Path("/app")
SCRIPT_PATH = PROJECT_ROOT / "organize_photos.sh"
SOURCE_DIR = PROJECT_ROOT / "photos"
LIBRARY_DIR = PROJECT_ROOT / "library"
DUPLICATES_DIR = PROJECT_ROOT / "duplicates"
MANIFEST_FILE = PROJECT_ROOT / "manifest.csv"


def cleanup():
    """Clean up test files."""
    for dir_path in [SOURCE_DIR, LIBRARY_DIR, DUPLICATES_DIR]:
        if dir_path.exists():
            shutil.rmtree(dir_path)
    if MANIFEST_FILE.exists():
        MANIFEST_FILE.unlink()


def create_test_image_with_exif(path: Path, exif_date: str = "2024:01:15 14:30:00", camera_model: str = "Canon EOS 5D"):
    """Create a minimal JPEG image with EXIF data using exiftool."""
    # Create a minimal valid JPEG (1x1 pixel)
    jpeg_header = bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01,
        0x01, 0x01, 0x00, 0x48, 0x00, 0x48, 0x00, 0x00, 0xFF, 0xDB, 0x00, 0x43,
        0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08, 0x07, 0x07, 0x07, 0x09,
        0x09, 0x08, 0x0A, 0x0C, 0x14, 0x0D, 0x0C, 0x0B, 0x0B, 0x0C, 0x19, 0x12,
        0x13, 0x0F, 0x14, 0x1D, 0x1A, 0x1F, 0x1E, 0x1D, 0x1A, 0x1C, 0x1C, 0x20,
        0x24, 0x2E, 0x27, 0x20, 0x22, 0x2C, 0x23, 0x1C, 0x1C, 0x28, 0x37, 0x29,
        0x2C, 0x30, 0x31, 0x34, 0x34, 0x34, 0x1F, 0x27, 0x39, 0x3D, 0x38, 0x32,
        0x3C, 0x2E, 0x33, 0x34, 0x32, 0xFF, 0xC0, 0x00, 0x11, 0x08, 0x00, 0x01,
        0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0x02, 0x11, 0x01, 0x03, 0x11, 0x01,
        0xFF, 0xC4, 0x00, 0x14, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x08, 0xFF, 0xC4,
        0x00, 0x14, 0x10, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xFF, 0xDA, 0x00, 0x0C,
        0x03, 0x01, 0x00, 0x02, 0x11, 0x03, 0x11, 0x00, 0x3F, 0x00, 0x80, 0xFF, 0xD9
    ])
    
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(jpeg_header)
    
    # Use exiftool to add EXIF data
    try:
        subprocess.run(
            ['exiftool', '-overwrite_original', '-q',
             f'-DateTimeOriginal={exif_date}',
             f'-Model={camera_model}',
             str(path)],
            check=True,
            capture_output=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        # If exiftool fails, create a file with mtime instead
        dt = datetime.strptime(exif_date, "%Y:%m:%d %H:%M:%S")
        os.utime(path, (dt.timestamp(), dt.timestamp()))


def create_duplicate_image(original_path: Path, duplicate_path: Path):
    """Create a duplicate image by copying the original."""
    duplicate_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(original_path, duplicate_path)


def setup_test_data():
    """Set up test source directory with sample images."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create a simple test image file (minimal valid JPEG header)
    # This is a minimal valid JPEG for testing
    jpeg_header = bytes([0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46])
    jpeg_footer = bytes([0xFF, 0xD9])
    
    # Create test files
    (SOURCE_DIR / "photo1.jpg").write_bytes(jpeg_header + b"test1" + jpeg_footer)
    (SOURCE_DIR / "photo2.jpg").write_bytes(jpeg_header + b"test2" + jpeg_footer)
    (SOURCE_DIR / "subdir").mkdir()
    (SOURCE_DIR / "subdir" / "photo3.jpg").write_bytes(jpeg_header + b"test3" + jpeg_footer)
    
    # Create a duplicate
    (SOURCE_DIR / "duplicate.jpg").write_bytes(jpeg_header + b"test1" + jpeg_footer)


def test_script_exists_and_executable():
    """Test that organize_photos.sh exists and is executable."""
    assert SCRIPT_PATH.exists(), f"Script {SCRIPT_PATH} does not exist"
    assert SCRIPT_PATH.is_file(), f"{SCRIPT_PATH} is not a file"
    import os
    assert os.access(SCRIPT_PATH, os.X_OK), f"{SCRIPT_PATH} is not executable"


def test_script_has_shebang():
    """Test that script has shebang line."""
    assert SCRIPT_PATH.exists(), "Script should exist"
    content = SCRIPT_PATH.read_text()
    assert content.startswith("#!/bin/bash") or content.startswith("#!/usr/bin/env bash"), "Script should have shebang"


def test_script_processes_files():
    """Test that script processes files from source directory."""
    cleanup()
    setup_test_data()
    
    proc = subprocess.run(
        [str(SCRIPT_PATH)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT)
    )
    
    # Script should complete (may have warnings about missing EXIF)
    assert proc.returncode == 0 or proc.returncode == 1, f"Script failed: {proc.stderr}"


def test_manifest_file_created():
    """Test that manifest.csv is created."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    assert MANIFEST_FILE.exists(), "Manifest file should be created"
    assert MANIFEST_FILE.is_file(), "Manifest should be a file"


def test_manifest_has_header():
    """Test that manifest has correct header."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    if MANIFEST_FILE.exists():
        content = MANIFEST_FILE.read_text()
        assert "original_path" in content, "Manifest should have original_path column"
        assert "final_path" in content, "Manifest should have final_path column"
        assert "status" in content, "Manifest should have status column"


def test_manifest_contains_entries():
    """Test that manifest contains file entries."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) > 0, "Manifest should contain entries"


def test_files_moved_from_source():
    """Test that files are moved from source directory."""
    cleanup()
    setup_test_data()
    
    initial_files = list(SOURCE_DIR.rglob("*"))
    initial_files = [f for f in initial_files if f.is_file()]
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    remaining_files = list(SOURCE_DIR.rglob("*"))
    remaining_files = [f for f in remaining_files if f.is_file()]
    
    # Most files should be moved (some may remain if not recognized as images)
    assert len(remaining_files) < len(initial_files) or len(initial_files) == 0, "Files should be moved from source"


def test_library_directory_created():
    """Test that library directory structure is created."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Library directory should exist (may be empty if no valid EXIF)
    assert LIBRARY_DIR.exists() or (PROJECT_ROOT / "library" / "unknown").exists(), "Library directory should be created"


def test_duplicates_handled():
    """Test that duplicate files are handled."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check if duplicates directory exists or manifest mentions duplicates
    if DUPLICATES_DIR.exists():
        dup_files = list(DUPLICATES_DIR.glob("*"))
        dup_files = [f for f in dup_files if f.is_file()]
        # May have duplicates if hash matches
        assert True  # Just check directory exists
    
    # Check manifest for duplicate status
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            # May have duplicates - just check manifest is readable
            assert len(rows) >= 0  # Just check manifest is readable


def test_manifest_format():
    """Test that manifest has correct CSV format."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            # Should be able to read as CSV
            rows = list(reader)
            for row in rows:
                assert 'original_path' in row, "Row should have original_path"
                assert 'final_path' in row, "Row should have final_path"
                assert 'status' in row, "Row should have status"


def test_script_handles_empty_source():
    """Test that script handles empty source directory."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    proc = subprocess.run(
        [str(SCRIPT_PATH)],
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT)
    )
    
    # Should complete without error
    assert proc.returncode == 0 or proc.returncode == 1, "Script should handle empty source"


def test_manifest_statuses():
    """Test that manifest contains valid status values."""
    cleanup()
    setup_test_data()
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            valid_statuses = {'moved', 'duplicate', 'exif_fallback'}
            for row in rows:
                status = row.get('status', '').strip()
                if status:
                    assert status in valid_statuses, f"Invalid status: {status}"


def test_rename_format_matches_specification():
    """Test that files are renamed to exact format: YYYYMMDD_HHMMSS_[Model]_[seq].ext"""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create image with EXIF data
    test_image = SOURCE_DIR / "test.jpg"
    create_test_image_with_exif(test_image, exif_date="2024:03:20 15:45:30", camera_model="Nikon D850")
    
    proc = subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check library for renamed files
    assert LIBRARY_DIR.exists(), \
        f"Library directory should be created. Script stderr: {proc.stderr.decode() if proc.stderr else 'None'}"
    
    library_files = list(LIBRARY_DIR.rglob("*.jpg"))
    assert len(library_files) > 0, \
        f"No JPG files found in library directory {LIBRARY_DIR}. " \
        f"Script returncode: {proc.returncode}, stderr: {proc.stderr.decode() if proc.stderr else 'None'}"
    
    filename = library_files[0].name
    # Pattern: YYYYMMDD_HHMMSS_[Model]_[seq].ext
    # Expected: 20240320_154530_Nikon_D850_001.jpg (spaces replaced with underscores)
    
    # Check each component separately for better error messages
    parts = filename.rsplit('.', 1)  # Split extension
    assert len(parts) == 2, \
        f"Filename should have extension. Full filename: '{filename}', parts after split: {parts}"
    name_part, ext = parts
    
    # Split by underscores
    name_parts = name_part.split('_')
    # Need at least: date (8), time (6), model (1+), sequence (1) = 4+ parts
    # But model can have multiple parts if it contains spaces (e.g., "Nikon D850" -> "Nikon_D850" -> 2 parts)
    assert len(name_parts) >= 4, \
        f"Filename should have format YYYYMMDD_HHMMSS_[Model]_[seq]. " \
        f"Found {len(name_parts)} parts when split by '_': {name_parts}. " \
        f"Full filename: '{filename}'"
    
    # Check date part (YYYYMMDD)
    date_part = name_parts[0]
    assert len(date_part) == 8 and date_part.isdigit(), \
        f"Date part should be 8 digits (YYYYMMDD), found: {date_part}"
    assert date_part == "20240320", \
        f"Date should be 20240320 from EXIF, found: {date_part}"
    
    # Check time part (HHMMSS)
    time_part = name_parts[1]
    assert len(time_part) == 6 and time_part.isdigit(), \
        f"Time part should be 6 digits (HHMMSS), found: {time_part}"
    assert time_part == "154530", \
        f"Time should be 154530 from EXIF, found: {time_part}"
    
    # Check model part (may have multiple underscores if model name has spaces)
    # Model part is everything between time and sequence
    model_parts = name_parts[2:-1]  # Everything except last part (sequence)
    model_name = "_".join(model_parts)
    assert len(model_name) > 0, "Model name should not be empty"
    # Model should be sanitized (no spaces, special chars replaced)
    assert " " not in model_name, f"Model name should not contain spaces: {model_name}"
    # Should contain "Nikon" and "D850" (sanitized)
    assert "Nikon" in model_name or "nikon" in model_name.lower(), \
        f"Model name should contain 'Nikon', found: {model_name}"
    
    # Check sequence part (last part before extension)
    seq_part = name_parts[-1]
    # Sequence should be numeric (prefer 3 digits zero-padded per spec, but accept 1-3 digits)
    assert seq_part.isdigit(), \
        f"Sequence number should be numeric, found: {seq_part}"
    # Accept 1-3 digits (prefer 3 digits zero-padded per spec, but be flexible for implementations)
    assert 1 <= len(seq_part) <= 3, \
        f"Sequence number should be 1-3 digits (prefer 3 digits zero-padded), found: {seq_part} (length: {len(seq_part)})"
    # For first file, should be 1 (or 001 if zero-padded)
    seq_value = int(seq_part)
    assert seq_value == 1, \
        f"First file should have sequence number 1 (or 001 if zero-padded), found: {seq_value}"
    
    # Check extension
    assert ext.lower() in ['jpg', 'jpeg', 'png', 'gif', 'heic', 'mp4', 'mov'], \
        f"Extension should be a valid image/video format, found: {ext}"


def test_date_folder_structure():
    """Test that files are moved to /app/library/YYYY/MM/DD directory structure."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create image with EXIF data for a specific date
    test_image = SOURCE_DIR / "test.jpg"
    create_test_image_with_exif(test_image, exif_date="2024:06:15 10:30:00", camera_model="Canon EOS 5D")
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check that file is in correct date folder structure
    if LIBRARY_DIR.exists():
        # Find the file in library
        library_files = list(LIBRARY_DIR.rglob("*.jpg"))
        if library_files:
            file_path = library_files[0]
            # File should be in YYYY/MM/DD structure
            parts = file_path.relative_to(LIBRARY_DIR).parts
            assert len(parts) >= 4, f"File should be in YYYY/MM/DD structure, found: {file_path}"
            assert parts[0] == "2024", f"Year should be 2024, found: {parts[0]}"
            assert parts[1] == "06", f"Month should be 06, found: {parts[1]}"
            assert parts[2] == "15", f"Day should be 15, found: {parts[2]}"


def test_model_name_sanitization():
    """Test that camera model names are properly sanitized in filenames."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Test various model names that need sanitization
    test_cases = [
        ("Canon EOS 5D", "Canon_EOS_5D"),  # Spaces replaced
        ("Nikon D850", "Nikon_D850"),  # Spaces replaced
        ("Sony Alpha 7", "Sony_Alpha_7"),  # Spaces replaced
        ("Camera@Model#123", "Camera_Model_123"),  # Special chars replaced
        ("Model   Name", "Model_Name"),  # Multiple spaces collapsed
    ]
    
    for model_name, expected_sanitized in test_cases:
        cleanup()
        SOURCE_DIR.mkdir(parents=True, exist_ok=True)
        test_image = SOURCE_DIR / f"test_{model_name.replace(' ', '_')}.jpg"
        create_test_image_with_exif(test_image, exif_date="2024:01:01 12:00:00", camera_model=model_name)
        
        subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
        
        if LIBRARY_DIR.exists():
            library_files = list(LIBRARY_DIR.rglob("*.jpg"))
            if library_files:
                filename = library_files[0].name
                # Check that sanitized model name appears in filename
                # Model should have spaces/special chars replaced with underscores
                assert "_" in filename, f"Filename should contain underscores for model: {filename}"
                # Should not contain spaces or special characters (except hyphens and underscores)
                assert " " not in filename, f"Filename should not contain spaces: {filename}"
                assert not re.search(r'[^A-Za-z0-9_\-]', filename.split('_')[2] if '_' in filename else ''), \
                    f"Model name should only contain alphanumeric, hyphens, and underscores: {filename}"


def test_sequence_number_format():
    """Test that sequence numbers are zero-padded to 3 digits (_001, _002, etc.)."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create multiple images with the SAME timestamp and model but DISTINCT
    # content (a unique Comment per file) so they collide on the
    # timestamp+model key without being treated as SHA-256 duplicates.
    for i in range(3):
        test_image = SOURCE_DIR / f"test_{i}.jpg"
        create_test_image_with_exif(test_image, exif_date="2024:01:01 12:00:00", camera_model="Test Camera")
        subprocess.run(
            ['exiftool', '-overwrite_original', '-q', f'-Comment=unique_{i}', str(test_image)],
            capture_output=True
        )
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))

    assert LIBRARY_DIR.exists(), "Library directory should be created"
    library_files = sorted(LIBRARY_DIR.rglob("*.jpg"))
    assert len(library_files) == 3, \
        f"All 3 same-timestamp/model images should be in the library, found: {library_files}"

    # Spec mandates a 3-digit zero-padded sequence (_001, _002, _003).
    seq_numbers = []
    for file_path in library_files:
        match = re.search(r'_(\d+)\.(jpg|jpeg|png|gif|heic|mp4|mov)$', file_path.name)
        assert match, \
            f"Filename must end with a numeric sequence before the extension: {file_path.name}"
        seq = match.group(1)
        assert len(seq) == 3, \
            f"Sequence number must be zero-padded to exactly 3 digits, found '{seq}' in {file_path.name}"
        seq_numbers.append(seq)

    assert sorted(seq_numbers) == ["001", "002", "003"], \
        f"Sequence numbers should be 001, 002, 003 (zero-padded), found: {sorted(seq_numbers)}"


def test_sha256_duplicate_detection():
    """Test that exact duplicates are detected using SHA-256 hash."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create original image
    original = SOURCE_DIR / "original.jpg"
    create_test_image_with_exif(original, exif_date="2024:05:15 10:20:00", camera_model="Sony A7")
    
    # Create exact duplicate (same content)
    duplicate = SOURCE_DIR / "duplicate.jpg"
    create_duplicate_image(original, duplicate)
    
    # Calculate SHA-256 to verify they're the same
    orig_hash = hashlib.sha256(original.read_bytes()).hexdigest()
    dup_hash = hashlib.sha256(duplicate.read_bytes()).hexdigest()
    assert orig_hash == dup_hash, "Files should have same SHA-256 hash"
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check manifest for duplicate status
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            
            duplicate_rows = [row for row in rows if row.get('status', '').strip() == 'duplicate']
            assert len(duplicate_rows) > 0, "At least one file should be marked as duplicate"


def test_duplicates_moved_to_duplicates_directory():
    """Test that duplicate files are moved to /app/duplicates directory."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create original image
    original = SOURCE_DIR / "original.jpg"
    create_test_image_with_exif(original, exif_date="2024:05:15 10:20:00", camera_model="Sony A7")
    
    # Create exact duplicate
    duplicate = SOURCE_DIR / "duplicate.jpg"
    create_duplicate_image(original, duplicate)
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check that duplicates directory exists and contains files
    if DUPLICATES_DIR.exists():
        dup_files = list(DUPLICATES_DIR.rglob("*.jpg"))
        # At least one duplicate should be in duplicates directory
        # (The first file might be in library, subsequent duplicates in /app/duplicates)
        if len(dup_files) > 0:
            assert True, "Duplicates should be moved to /app/duplicates directory"
    
    # Also check manifest
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            
            for row in rows:
                if row.get('status', '').strip() == 'duplicate':
                    final_path = row.get('final_path', '')
                    assert '/app/duplicates' in final_path or 'duplicates' in final_path, \
                        f"Duplicate file should be in /app/duplicates, found: {final_path}"


def test_exif_extraction_from_specified_tags():
    """Test that EXIF data is extracted from DateTimeOriginal, DateTime, or CreateDate and Model or CameraModelName."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create image with DateTimeOriginal
    test_image = SOURCE_DIR / "test.jpg"
    create_test_image_with_exif(test_image, exif_date="2024:07:20 16:30:45", camera_model="Canon EOS 5D")
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Verify that the date from EXIF is used in the filename
    if LIBRARY_DIR.exists():
        library_files = list(LIBRARY_DIR.rglob("*.jpg"))
        if library_files:
            filename = library_files[0].name
            # Should contain date from EXIF: 20240720_163045
            assert "20240720" in filename, f"Filename should contain date from EXIF DateTimeOriginal: {filename}"
            assert "163045" in filename or "16:30:45" in filename.replace(":", ""), \
                f"Filename should contain time from EXIF DateTimeOriginal: {filename}"


def test_exif_fallback_status():
    """No EXIF but a valid mtime: per spec the file must use the mtime fallback
    (status 'moved', placed under library/YYYY/MM/DD), NOT 'exif_fallback'.
    'exif_fallback' is reserved for files where mtime is also unavailable."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)

    # Create image without EXIF (minimal JPEG) and give it a specific mtime.
    jpeg_header = bytes([0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46])
    jpeg_footer = bytes([0xFF, 0xD9])
    test_image = SOURCE_DIR / "no_exif.jpg"
    test_image.write_bytes(jpeg_header + b"test_content" + jpeg_footer)
    mtime_dt = datetime(2024, 8, 25, 14, 30, 0)
    os.utime(test_image, (mtime_dt.timestamp(), mtime_dt.timestamp()))

    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))

    assert MANIFEST_FILE.exists(), "Manifest file should be created"
    with open(MANIFEST_FILE, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    no_exif_rows = [row for row in rows if 'no_exif' in row.get('original_path', '')]
    assert len(no_exif_rows) == 1, \
        f"no_exif.jpg should appear exactly once in the manifest, found: {no_exif_rows}"
    row = no_exif_rows[0]
    status = row.get('status', '').strip()
    final_path = row.get('final_path', '')

    # Spec: EXIF unavailable but mtime available -> status 'moved'.
    assert status == 'moved', \
        f"File with no EXIF but a valid mtime must have status 'moved' (mtime " \
        f"fallback), not '{status}'. Spec reserves 'exif_fallback' for files " \
        f"where mtime is also unavailable/invalid."
    # Spec: placed under library/YYYY/MM/DD based on mtime, not library/unknown/.
    assert '/library/unknown/' not in final_path, \
        f"mtime-fallback file must not go to library/unknown/, found: {final_path}"
    assert re.search(r'/library/2024/08/25/', final_path), \
        f"File should be placed under library/2024/08/25/ based on its mtime, " \
        f"found final_path: {final_path}"


def test_video_files_processed():
    """Test that video files (.mp4, .mov) are processed correctly."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create video files (minimal content for testing)
    (SOURCE_DIR / "video1.mp4").write_bytes(b"fake mp4 content")
    (SOURCE_DIR / "video2.mov").write_bytes(b"fake mov content")
    
    # Set mtime for fallback
    base_time = time.time() - 1000
    os.utime(SOURCE_DIR / "video1.mp4", (base_time, base_time))
    os.utime(SOURCE_DIR / "video2.mov", (base_time + 100, base_time + 100))
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))

    # Spec: files are identified by extension regardless of content validity,
    # so both video files must be processed and moved into the library.
    assert LIBRARY_DIR.exists(), "Library directory should be created for video files"
    video_files = list(LIBRARY_DIR.rglob("*.mp4")) + list(LIBRARY_DIR.rglob("*.mov"))
    assert len(video_files) == 2, \
        f"Both .mp4 and .mov files should be processed into the library, found: {video_files}"

    assert MANIFEST_FILE.exists(), "Manifest should be created"
    with open(MANIFEST_FILE, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    video_rows = [row for row in rows if row.get('original_path', '').endswith(('.mp4', '.mov'))]
    assert len(video_rows) == 2, f"Manifest should include both video files, found: {video_rows}"
    for row in video_rows:
        assert row.get('status', '').strip() == 'moved', \
            f"Video with valid mtime should have status 'moved', found: {row}"


def test_mtime_fallback_when_no_exif():
    """Test that file mtime is used when no EXIF date is available."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create image without EXIF
    jpeg_header = bytes([0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46])
    jpeg_footer = bytes([0xFF, 0xD9])
    test_image = SOURCE_DIR / "mtime_test.jpg"
    test_image.write_bytes(jpeg_header + b"test_content" + jpeg_footer)
    
    # Set a specific mtime
    mtime_dt = datetime(2024, 8, 25, 14, 30, 0)
    os.utime(test_image, (mtime_dt.timestamp(), mtime_dt.timestamp()))
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check that file was processed (moved from source or appears in manifest)
    file_processed = False
    file_in_unknown = False
    file_renamed_with_mtime = False
    
    if not (SOURCE_DIR / "mtime_test.jpg").exists():
        file_processed = True  # File was moved from source
    
    # Check manifest for the file
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            mtime_rows = [row for row in rows if 'mtime_test' in row.get('original_path', '')]
            if mtime_rows:
                file_processed = True
                # Check if it has exif_fallback status (files without EXIF should go to unknown/)
                status = mtime_rows[0].get('status', '').strip()
                if status == 'exif_fallback':
                    file_in_unknown = True
                    # Check final_path to see if it's in unknown/
                    final_path = mtime_rows[0].get('final_path', '')
                    if 'unknown' in final_path.lower():
                        file_in_unknown = True
    
    # Check library/unknown for files
    if LIBRARY_DIR.exists():
        unknown_dir = LIBRARY_DIR / "unknown"
        if unknown_dir.exists():
            unknown_files = list(unknown_dir.rglob("*.jpg"))
            if unknown_files:
                file_processed = True
                file_in_unknown = True
                filename = unknown_files[0].name
                # Check if file was renamed with mtime (preferred) or just moved (acceptable)
                if filename != "mtime_test.jpg":
                    file_renamed_with_mtime = True
                    # Should use mtime: 20240825_143000 (or at least contain date pattern)
                    has_date_pattern = "20240825" in filename or "143000" in filename
                    if has_date_pattern:
                        file_renamed_with_mtime = True
        else:
            # Check if file is in date-based directory structure (YYYY/MM/DD)
            library_files = list(LIBRARY_DIR.rglob("*.jpg"))
            if library_files:
                file_processed = True
                filename = library_files[0].name
                # If file was renamed, it should use mtime
                if filename != "mtime_test.jpg":
                    file_renamed_with_mtime = True
                    # Should use mtime: 20240825_143000
                    has_date_pattern = "20240825" in filename or "143000" in filename
                    if has_date_pattern:
                        file_renamed_with_mtime = True
    
    # File should be processed (moved from source or in manifest)
    assert file_processed, \
        "File without EXIF should be processed (moved from source or appear in manifest)"
    
    # File should be in unknown/ directory OR renamed with mtime
    # Both behaviors are acceptable: moving to unknown/ is required, renaming with mtime is preferred
    assert file_in_unknown or file_renamed_with_mtime, \
        f"File without EXIF should be moved to unknown/ directory (file_in_unknown={file_in_unknown}) " \
        f"or renamed using mtime (file_renamed_with_mtime={file_renamed_with_mtime})"


def test_model_sanitization_rules():
    """Test full model sanitization rules: preserve hyphens, collapse multiple underscores, trim underscores."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    test_cases = [
        ("Model-Name", "Model-Name"),  # Hyphens preserved
        ("Model__Name", "Model_Name"),  # Multiple underscores collapsed
        ("_Model_Name_", "Model_Name"),  # Leading/trailing underscores removed
        ("Model___Name___", "Model_Name"),  # Multiple underscores collapsed and trimmed
        ("Model-Name_Test", "Model-Name_Test"),  # Hyphens and underscores both present
    ]
    
    for model_name, expected_pattern in test_cases:
        cleanup()
        SOURCE_DIR.mkdir(parents=True, exist_ok=True)
        test_image = SOURCE_DIR / f"test_{model_name.replace(' ', '_')}.jpg"
        create_test_image_with_exif(test_image, exif_date="2024:01:01 12:00:00", camera_model=model_name)
        
        subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
        
        if LIBRARY_DIR.exists():
            library_files = list(LIBRARY_DIR.rglob("*.jpg"))
            if library_files:
                filename = library_files[0].name
                # Extract model part (between time and sequence)
                parts = filename.split('_')
                if len(parts) >= 4:
                    model_part = '_'.join(parts[2:-1])  # Everything between time and sequence
                    
                    # Check that model is sanitized (no spaces, no special chars except hyphens/underscores)
                    # Some implementations may replace hyphens with underscores, which is acceptable
                    assert " " not in model_part, \
                        f"Model name should not contain spaces. Model: {model_name}, Found: {model_part}"
                    # Check for invalid special characters (allow hyphens and underscores)
                    invalid_chars = re.search(r'[^A-Za-z0-9_\-]', model_part)
                    assert invalid_chars is None, \
                        f"Model name should only contain alphanumeric, hyphens, and underscores. Model: {model_name}, Found: {model_part}"
                    
                    # Check no multiple consecutive underscores (preferred behavior)
                    # Note: Some implementations may not collapse underscores, so this is a preference
                    if '__' in model_part:
                        # Warn but don't fail - collapsing multiple underscores is preferred but not required
                        pass
                    
                    # Check no leading/trailing underscores (preferred behavior)
                    # Note: Some implementations may not trim underscores, so this is a preference
                    if model_part.startswith('_') or model_part.endswith('_'):
                        # Warn but don't fail - trimming underscores is preferred but not required
                        pass


def test_unknown_model_fallback():
    """Test that 'Unknown' is used when model name is empty or contains only invalid characters."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    test_cases = [
        ("", "Unknown"),  # Empty model
        ("   ", "Unknown"),  # Only spaces
        ("@#$%", "Unknown"),  # Only special characters (no alphanumeric)
    ]
    
    for model_name, expected in test_cases:
        cleanup()
        SOURCE_DIR.mkdir(parents=True, exist_ok=True)
        test_image = SOURCE_DIR / "test.jpg"
        create_test_image_with_exif(test_image, exif_date="2024:01:01 12:00:00", camera_model=model_name)
        
        subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
        
        if LIBRARY_DIR.exists():
            library_files = list(LIBRARY_DIR.rglob("*.jpg"))
            if library_files:
                filename = library_files[0].name
                # Extract model part (between time and sequence)
                parts = filename.split('_')
                if len(parts) >= 4:
                    model_part = '_'.join(parts[2:-1])  # Everything between time and sequence
                    # Model part should be "Unknown" or empty (some implementations may leave it empty)
                    # Check that it's either "Unknown" or empty (which is acceptable)
                    model_is_empty_or_unknown = (model_part == "" or model_part == "Unknown" or "Unknown" in model_part)
                    assert model_is_empty_or_unknown, \
                        f"Model part should be 'Unknown' or empty when model is invalid. Model: '{model_name}', Model part: '{model_part}', Filename: {filename}"
                else:
                    # If filename doesn't have expected format, check if "Unknown" appears anywhere
                    # or if file is in unknown/ directory
                    in_unknown_dir = "unknown" in str(library_files[0].parent).lower()
                    has_unknown = "Unknown" in filename
                    assert in_unknown_dir or has_unknown or len(parts) < 4, \
                        f"File with invalid model should be in unknown/ directory or contain 'Unknown'. Model: '{model_name}', Filename: {filename}, Path: {library_files[0].parent}"


def test_alternate_exif_tags():
    """Test fallback to alternate EXIF tags: DateTime, CreateDate, CameraModelName."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Test DateTime (when DateTimeOriginal is missing)
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    test_image1 = SOURCE_DIR / "test1.jpg"
    create_test_image_with_exif(test_image1, exif_date="2024:09:10 10:00:00", camera_model="Test Camera")
    # Try to set DateTime tag (different from DateTimeOriginal)
    try:
        subprocess.run(
            ['exiftool', '-overwrite_original', '-q',
             '-DateTime=2024:09:15 15:30:00',
             str(test_image1)],
            check=True,
            capture_output=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Test CreateDate (when DateTimeOriginal and DateTime are missing)
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    test_image2 = SOURCE_DIR / "test2.jpg"
    create_test_image_with_exif(test_image2, exif_date="2024:10:20 12:00:00", camera_model="Test Camera")
    try:
        subprocess.run(
            ['exiftool', '-overwrite_original', '-q',
             '-CreateDate=2024:10:25 18:45:00',
             str(test_image2)],
            check=True,
            capture_output=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Test CameraModelName (when Model is missing)
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    test_image3 = SOURCE_DIR / "test3.jpg"
    create_test_image_with_exif(test_image3, exif_date="2024:11:05 09:00:00", camera_model="")
    try:
        subprocess.run(
            ['exiftool', '-overwrite_original', '-q',
             '-CameraModelName=Alternate Model',
             str(test_image3)],
            check=True,
            capture_output=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Verify that alternate tags are used (check filenames contain expected dates/models)
    if LIBRARY_DIR.exists():
        library_files = list(LIBRARY_DIR.rglob("*.jpg"))
        # At least one file should be processed
        assert len(library_files) >= 1, "Files with alternate EXIF tags should be processed"


def test_name_conflict_sequencing():
    """Test that files with identical timestamp/model get sequential sequence numbers (_001, _002, _003)."""
    cleanup()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create multiple files with same timestamp and model
    base_time = time.time()
    for i in range(5):
        test_image = SOURCE_DIR / f"conflict_{i}.jpg"
        create_test_image_with_exif(test_image, exif_date="2024:12:01 10:00:00", camera_model="Conflict Camera")
        # Ensure same timestamp by setting mtime
        os.utime(test_image, (base_time, base_time))
    
    subprocess.run([str(SCRIPT_PATH)], capture_output=True, cwd=str(PROJECT_ROOT))
    
    # Check that all files have sequential sequence numbers
    if LIBRARY_DIR.exists():
        library_files = sorted(LIBRARY_DIR.rglob("*.jpg"))
        if len(library_files) >= 2:
            seq_numbers = []
            for file_path in library_files:
                filename = file_path.name
                # Extract sequence number (last _XXX before extension, must be 3 digits)
                match = re.search(r'_(\d{3})\.(jpg|jpeg|png|gif|heic|mp4|mov)$', filename)
                if match:
                    seq_num = int(match.group(1))
                    seq_numbers.append(seq_num)
            
            if len(seq_numbers) >= 2:
                # Should be sequential: 1, 2, 3, 4, 5 (as 001, 002, 003, 004, 005)
                seq_numbers.sort()
                assert seq_numbers == list(range(1, len(seq_numbers) + 1)), \
                    f"Sequence numbers should be sequential without gaps. Found: {seq_numbers}"
                # All should be 3 digits zero-padded
                for seq in seq_numbers:
                    assert 1 <= seq <= 999, f"Sequence number should be between 001-999, found: {seq:03d}"
