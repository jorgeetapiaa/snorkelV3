const mongoose = require('mongoose');

const InspectionSchema = new mongoose.Schema(
  {
    hive: { type: mongoose.Schema.Types.ObjectId, ref: 'Hive', required: true, index: true },
    inspectedAt: { type: Date, required: true, index: true },
    colonyStrength: {
      type: String,
      enum: ['collapsing', 'weak', 'medium', 'strong'],
      required: true
    },
    broodFrames: { type: Number, required: true, min: 0, max: 20 },
    broodPattern: {
      type: String,
      enum: ['solid', 'patchy', 'spotty', 'none'],
      required: true
    },
    queenSeen: { type: Boolean, required: true },
    queenCells: {
      type: String,
      enum: ['none', 'swarm', 'supersedure', 'emergency'],
      default: 'none'
    },
    foodStoresKg: { type: Number, required: true, min: 0 },
    varroaMitesPer100Bees: { type: Number, required: true, min: 0 },
    smallHiveBeetleCount: { type: Number, default: 0, min: 0 },
    diseaseSigns: [
      {
        type: String,
        enum: ['chalkbrood', 'sacbrood', 'american-foulbrood-suspect', 'european-foulbrood-suspect', 'deformed-wing-virus']
      }
    ],
    temperament: {
      type: String,
      enum: ['calm', 'watchful', 'defensive', 'aggressive'],
      default: 'calm'
    },
    notes: { type: String, trim: true }
  },
  { timestamps: true }
);

module.exports = mongoose.model('Inspection', InspectionSchema);
