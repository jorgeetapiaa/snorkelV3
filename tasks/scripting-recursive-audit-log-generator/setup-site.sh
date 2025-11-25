#!/bin/bash
# Setup script to create test site directory with various files, directories, and symlinks
# This script creates files with different permissions and types for testing

cd "$(dirname "$0")/site" || exit 1

# Create symlinks
ln -sf hello.txt symlink_to_hello.txt
ln -sf src/utils/helper.py src/symlink_helper.py
ln -sf nonexistent.txt broken_symlink.txt

# Set permissions for testing anomalies
# World-writable file
chmod 777 public_file.txt 2>/dev/null || true

# Setuid file (may not work in all environments)
chmod 4755 setuid_file.txt 2>/dev/null || true

# Setgid directory (may not work in all environments)
chmod 2755 special_dir 2>/dev/null || true

echo "Site directory setup complete!"

