import { randomUUID } from 'crypto';
import type { BookingId, CustomerId, EventId, SeatId } from '../types/ids.js';
import type { Booking } from '../models/Booking.js';
import type { BookingStats } from '../models/BookingStats.js';
import { BookingRepository } from '../repositories/BookingRepository.js';
import { CustomerRepository } from '../repositories/CustomerRepository.js';
import { EventRepository } from '../repositories/EventRepository.js';
import { VenueRepository } from '../repositories/VenueRepository.js';
import { WaitlistRepository } from '../repositories/WaitlistRepository.js';
import { AuditRepository } from '../repositories/AuditRepository.js';
import { AvailabilityService } from './AvailabilityService.js';
import { PricingService } from './PricingService.js';
import { RefundService } from './RefundService.js';
import { BusinessRuleError, NotFoundError } from '../types/errors.js';
import type { CreateBookingDto, BookingResponseDto, RefundResponseDto } from '../types/dtos.js';
import { getDb } from '../db/client.js';

const MAX_TICKETS_PER_CUSTOMER = 8;
const HOLD_TTL_SECONDS = 300;

export class BookingService {
  private availability = new AvailabilityService();
  private pricing = new PricingService();
  private refund = new RefundService();
  private bookingRepo = new BookingRepository();
  private customerRepo = new CustomerRepository();
  private eventRepo = new EventRepository();
  private venueRepo = new VenueRepository();
  private waitlistRepo = new WaitlistRepository();
  private auditRepo = new AuditRepository();

  async createBooking(dto: CreateBookingDto): Promise<BookingResponseDto> {
    const [customer, event] = await Promise.all([
      this.customerRepo.findById(dto.customerId),
      this.eventRepo.findById(dto.eventId),
    ]);

    if (customer.status !== 'active') throw new BusinessRuleError('Customer account is not in good standing');
    if (event.status !== 'scheduled' || event.scheduledAt <= new Date()) throw new BusinessRuleError('Event is not available for booking');

    const minAge = event.restrictions['min_age'];
    if (minAge !== undefined && customer.age < Number(minAge)) throw new BusinessRuleError('Customer does not meet age requirement');

    const currentTickets = customer.ticketHistory[dto.eventId] ?? 0;
    if (currentTickets >= MAX_TICKETS_PER_CUSTOMER) throw new BusinessRuleError('Ticket limit reached for this event');

    const venue = await this.venueRepo.findById(event.venueId);
    const allSeats = venue.sections.flatMap((s) => s.seatIds);
    this.availability.registerEvent(event.id);
    const available = this.availability.getAvailableSeats(event, allSeats);

    for (const seatId of dto.seatIds) {
      if (!available.includes(seatId)) throw new BusinessRuleError(`Seat '${seatId}' is not available`);
    }

    const breakdown = this.pricing.calculatePrice(event, dto.seatIds, customer);
    const bookingId = `BK${randomUUID().replace(/-/g, '').slice(0, 8).toUpperCase()}`;
    this.pricing.lockPrice(bookingId, breakdown);

    const holdId = this.availability.hold(event.id, dto.seatIds, HOLD_TTL_SECONDS);
    this.availability.confirmHold(holdId);

    const booking = await this.bookingRepo.create({
      customerId: dto.customerId,
      eventId: dto.eventId,
      seatIds: dto.seatIds,
      totalPrice: breakdown.totalPrice,
      hasCancellationCoverage: dto.hasCancellationCoverage ?? false,
      nonRefundableAmount: 0,
      discountsApplied: breakdown.discountsApplied,
      status: 'pending',
    });

    await this.bookingRepo.updateStatus(booking.id, 'confirmed', { status: 'confirmed', transitionedAt: new Date(), actorId: dto.customerId });
    await this.bookingRepo.recordPayment(booking.id, breakdown.totalPrice);
    await this.customerRepo.updateTicketHistory(dto.customerId, dto.eventId, currentTickets + dto.seatIds.length);

    await this.auditRepo.log('booking_created', booking.id, dto.customerId, {
      eventId: dto.eventId,
      seatIds: dto.seatIds,
      totalPrice: breakdown.totalPrice,
    });

    const responseBreakdown = customer.isMember
      ? breakdown
      : { ...breakdown, loyaltyDiscount: 0, discountsApplied: breakdown.discountsApplied.filter(d => d !== 'member') };
    return { bookingId: booking.id, customerId: dto.customerId, eventId: dto.eventId, seatIds: dto.seatIds, totalPrice: breakdown.totalPrice, priceBreakdown: responseBreakdown, status: 'confirmed', createdAt: booking.createdAt.toISOString() };
  }

  async cancelBooking(bookingId: BookingId, actorId: string): Promise<RefundResponseDto> {
    const booking = await this.bookingRepo.findById(bookingId);
    if (booking.status === 'expired' || booking.status === 'completed') {
      throw new BusinessRuleError(`Cannot cancel booking in status '${booking.status}'`);
    }

    await this.bookingRepo.updateStatus(bookingId, 'cancellation_requested', { status: 'cancellation_requested', transitionedAt: new Date(), actorId });
    await this.bookingRepo.updateStatus(bookingId, 'cancelled', { status: 'cancelled', transitionedAt: new Date(), actorId: 'system' });

    this.availability.releaseSeats(booking.eventId, booking.seatIds);

    const refundCalc = this.refund.calculate(booking, new Date());
    const promoted = await this.waitlistRepo.promoteNext(booking.eventId);

    await this.auditRepo.log('booking_cancelled', bookingId, actorId, {
      refundAmount: refundCalc.refundAmount,
      waitlistPromoted: promoted,
    });

    return { bookingId, refundAmount: refundCalc.refundAmount, policyApplied: refundCalc.policyApplied, processedAt: refundCalc.processedAt.toISOString() };
  }

  async getStats(eventId: EventId): Promise<BookingStats> {
    const event = await this.eventRepo.findById(eventId);
    const venue = await this.venueRepo.findById(event.venueId);
    const [confirmed, cancelled, waitlistCount] = await Promise.all([
      this.bookingRepo.findByEvent(eventId, 'confirmed'),
      this.bookingRepo.findByEvent(eventId, 'cancelled'),
      this.waitlistRepo.count(eventId),
    ]);
    const totalSeats = venue.sections.reduce((s, sec) => s + sec.capacity, 0);
    const confirmedCount = confirmed.length;
    return {
      eventId,
      totalSeats,
      confirmedCount,
      availableCount: totalSeats - confirmedCount,
      occupancyRate: totalSeats > 0 ? confirmedCount / totalSeats : 0,
      totalRevenue: confirmed.reduce((s, b) => s + b.payments.reduce((ps, p) => ps + p, 0), 0),
      cancellationCount: cancelled.length,
      waitlistCount,
    };
  }
}
