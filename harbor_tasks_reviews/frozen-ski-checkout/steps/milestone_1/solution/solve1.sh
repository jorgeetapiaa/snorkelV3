#!/bin/bash
set -euo pipefail

cd /app
sed -i "s/if (booking.status === 'expired' || booking.status === 'completed')/if (booking.status !== 'confirmed')/" services/BookingService.ts
