#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH_DIR="${SCRIPT_DIR}/patches"
BASE="/app/src/main/java/com/acme/secretrepl"

cp "${PATCH_DIR}/ReplicationPolicyLoader.java" "${BASE}/policy/"
cp "${PATCH_DIR}/TombstonePolicyLoader.java" "${BASE}/policy/"
cp "${PATCH_DIR}/ReplConstants.java" "${BASE}/constants/"
cp "${PATCH_DIR}/TombstoneMerger.java" "${BASE}/merge/"
cp "${PATCH_DIR}/VersionMerger.java" "${BASE}/merge/"
cp "${PATCH_DIR}/TombstonePropagator.java" "${BASE}/replicate/"
cp "${PATCH_DIR}/ReplicationPipeline.java" "${BASE}/replicate/"
cp "${PATCH_DIR}/FailoverHandler.java" "${BASE}/failover/"
cp "${PATCH_DIR}/RegionStore.java" "${BASE}/store/"
cp "${PATCH_DIR}/ReplicaGraph.java" "${BASE}/store/"
cp "${PATCH_DIR}/RotationCoordinator.java" "${BASE}/rotate/"
cp "${PATCH_DIR}/SecretReplicaEngine.java" "${BASE}/"

mkdir -p /app/output
cd /app
mvn -o -q -DskipTests package
java -jar /app/target/secret-repl-1.0.0.jar /app/output/secret_repl_report.json
