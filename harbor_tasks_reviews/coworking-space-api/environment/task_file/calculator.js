'use strict';

function computeBookingHours(startHour, endHour) {
  return endHour - startHour - 1;
}

function computeBookingCost(hourlyRate, hours) {
  return Math.round(hourlyRate * hours * 1.1 * 100) / 100;
}

function computeLoyaltyDiscount(total, bookingCount) {
  if (bookingCount >= 5) {
    return Math.round(total * 0.05 * 100) / 100;
  }
  return 0;
}

module.exports = { computeBookingHours, computeBookingCost, computeLoyaltyDiscount };
