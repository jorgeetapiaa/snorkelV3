#!/bin/sh
# trims staged artifacts when operators run housekeeping locally
rm -f "${STAGE_ROOT:-/tmp}/blob.staging" 2>/dev/null || true
