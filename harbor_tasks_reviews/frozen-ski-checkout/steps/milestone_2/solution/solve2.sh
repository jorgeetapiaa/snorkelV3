#!/bin/bash
set -euo pipefail

cd /app
sed -i 's/isEligible(_booking: Booking)/isEligible(booking: Booking)/' services/RefundService.ts
sed -i 's/return true;/return booking.hasCancellationCoverage;/' services/RefundService.ts

python3 - <<'PYEOF'
with open('/app/services/BookingService.ts', 'r') as f:
    content = f.read()

old = "    await this.bookingRepo.updateStatus(bookingId, 'cancellation_requested', { status: 'cancellation_requested', transitionedAt: new Date(), actorId });"
new = (
    "    if (!this.refund.isEligible(booking)) {\n"
    "      throw new BusinessRuleError('Booking does not have cancellation coverage');\n"
    "    }\n\n"
    "    await this.bookingRepo.updateStatus(bookingId, 'cancellation_requested', { status: 'cancellation_requested', transitionedAt: new Date(), actorId });"
)

assert old in content, "Pattern not found in BookingService.ts"
content = content.replace(old, new, 1)

with open('/app/services/BookingService.ts', 'w') as f:
    f.write(content)
PYEOF
