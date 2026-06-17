const mongoose = require('mongoose');

const ForageEventSchema = new mongoose.Schema(
  {
    apiary: { type: mongoose.Schema.Types.ObjectId, ref: 'Apiary', required: true, index: true },
    eventDate: { type: Date, required: true, index: true },
    eventType: {
      type: String,
      enum: ['nectar-flow', 'dearth', 'pesticide-spray-nearby', 'bloom-start', 'extreme-wind', 'rain-lock-in'],
      required: true
    },
    severity: {
      type: String,
      enum: ['low', 'medium', 'high'],
      default: 'medium'
    },
    distanceKm: { type: Number, min: 0 },
    notes: { type: String, trim: true }
  },
  { timestamps: true }
);

module.exports = mongoose.model('ForageEvent', ForageEventSchema);
