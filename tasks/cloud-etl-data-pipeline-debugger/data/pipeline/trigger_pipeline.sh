#!/bin/bash
# Data pipeline orchestration - Production ETL System
# Handles multi-stage data processing with dependency management
set -e  # Exit on error - partial fix (missing pipefail!)

PIPELINE_START=$(date +%s)
LOG_PREFIX="[PIPELINE]"

# Configuration: Environment overrides
ENABLE_VALIDATION=${ENABLE_VALIDATION:-true}
CLEANUP_ON_START=${CLEANUP_ON_START:-false}
MAX_RETRIES=${MAX_RETRIES:-0}
RUN_MODE=${RUN_MODE:-production}

echo "$LOG_PREFIX System initialization in $RUN_MODE mode"

# Stage 1: Pre-flight checks
if [ "$ENABLE_VALIDATION" = "true" ]; then
    echo "$LOG_PREFIX Validating environment and dependencies"
    if [ ! -f "/data/sample.csv" ]; then
        echo "$LOG_PREFIX ERROR: Source data missing"
        exit 1
    fi
    # Verify Python is available
    which python3 > /dev/null || exit 1
fi

# Stage 2: Optional cleanup for fresh runs
if [ "$CLEANUP_ON_START" = "true" ]; then
    echo "$LOG_PREFIX Cleaning previous outputs for fresh run"
    rm -f /data/output/data.parquet 2>/dev/null || true
    rm -f /data/query_result.txt 2>/dev/null || true
fi

# Stage 3: Data processing and analytics operations
# Run analytics query to generate business insights
echo "$LOG_PREFIX Initiating analytics query processing"
for attempt in $(seq 1 $((MAX_RETRIES + 1))); do
    if [ $attempt -gt 1 ]; then
        echo "$LOG_PREFIX Query retry attempt $attempt of $((MAX_RETRIES + 1))"
        sleep 1
    fi
    python3 /data/pipeline/query_athena.py 2>&1 | grep -v "^$" || true
    QUERY_RC=${PIPESTATUS[0]}
    if [ $QUERY_RC -eq 0 ]; then
        echo "$LOG_PREFIX Analytics query completed successfully"
        break
    fi
done

# Stage 4: ETL transformation processing
# Transform raw data into analytical format
echo "$LOG_PREFIX Initiating ETL transformation processing"
for attempt in $(seq 1 $((MAX_RETRIES + 1))); do
    if [ $attempt -gt 1 ]; then
        echo "$LOG_PREFIX Transform retry attempt $attempt of $((MAX_RETRIES + 1))"
        sleep 1
    fi
    python3 /data/pipeline/transform_to_parquet.py 2>&1 | grep -v "^$" || true
    TRANSFORM_RC=${PIPESTATUS[0]}
    if [ $TRANSFORM_RC -eq 0 ]; then
        echo "$LOG_PREFIX Transformation completed successfully"
        break
    fi
done

# Stage 5: Post-processing validation and health checks
if [ "$ENABLE_VALIDATION" = "true" ]; then
    echo "$LOG_PREFIX Running post-processing validation"
    VALIDATION_PASSED=true
    
    if [ ! -f "/data/output/data.parquet" ]; then
        echo "$LOG_PREFIX WARNING: Parquet output not found"
        VALIDATION_PASSED=false
    fi
    
    if [ ! -f "/data/query_result.txt" ]; then
        echo "$LOG_PREFIX WARNING: Query result not found"
        VALIDATION_PASSED=false
    fi
    
    if [ "$VALIDATION_PASSED" = "true" ]; then
        echo "$LOG_PREFIX All output validations passed"
    fi
fi

PIPELINE_END=$(date +%s)
DURATION=$((PIPELINE_END - PIPELINE_START))

echo "$LOG_PREFIX Pipeline execution finished (total: ${DURATION}s)"
echo "$LOG_PREFIX Exit codes - Query: $QUERY_RC, Transform: $TRANSFORM_RC"

# Return success if both stages succeeded
if [ $QUERY_RC -eq 0 ] && [ $TRANSFORM_RC -eq 0 ]; then
    echo "$LOG_PREFIX Status: SUCCESS"
    exit 0
else
    echo "$LOG_PREFIX Status: PARTIAL_FAILURE"
    exit 1
fi
