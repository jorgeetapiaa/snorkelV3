const mongoose = require('mongoose');

const InterventionLogSchema = new mongoose.Schema(
  {
    hive: { type: mongoose.Schema.Types.ObjectId, ref: 'Hive', required: true, index: true },
    performedAt: { type: Date, required: true, index: true },
    interventionType: {
      type: String,
      enum: ['feed', 'mite-treatment', 'queen-check', 'disease-isolation', 'pollination-hold', 'equipment-repair'],
      required: true
    },
    outcome: {
      type: String,
      enum: ['resolved', 'monitoring', 'unresolved'],
      default: 'monitoring'
    },
    notes: { type: String, trim: true }
  },
  { timestamps: true }
);

module.exports = mongoose.model('InterventionLog', InterventionLogSchema);
