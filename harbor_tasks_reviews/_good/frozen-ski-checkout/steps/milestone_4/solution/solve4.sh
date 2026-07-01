#!/bin/bash
set -euo pipefail

cd /app
sed -i 's/Math.floor(totalCount \/ this._pageSize) || 1/Math.ceil(totalCount \/ this._pageSize)/' utils/Paginator.ts
sed -i 's/hasNext: page <= totalPages/hasNext: page < totalPages/' utils/Paginator.ts
sed -i 's/const SENIOR_AGE = 66;/const SENIOR_AGE = 65;/' services/PricingService.ts
sed -i 's/customer.age > SENIOR_AGE/customer.age >= SENIOR_AGE/' services/PricingService.ts
sed -i 's/priceBreakdown: responseBreakdown/priceBreakdown: breakdown/' services/BookingService.ts
sed -i 's/isMember: !row.isMember/isMember: row.isMember/' repositories/CustomerRepository.ts
