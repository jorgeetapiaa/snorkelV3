#!/bin/bash
set -euo pipefail

cd /app
sed -i 's/this.failureCount > this.failureThreshold/this.failureCount >= this.failureThreshold/' utils/CircuitBreaker.ts
sed -i '/if (this.state === '\''probing'\'') {/{n;s|this.state = '\''suspended'\'';|this.state = '\''suspended'\''; this.suspendedAt = this.timeFn();|}' utils/CircuitBreaker.ts
