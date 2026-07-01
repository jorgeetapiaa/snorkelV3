const mongoose = require('mongoose');

const HiveSchema = new mongoose.Schema(
  {
    apiary: { type: mongoose.Schema.Types.ObjectId, ref: 'Apiary', required: true, index: true },
    tag: { type: String, required: true, trim: true },
    hiveType: {
      type: String,
      enum: ['langstroth', 'top-bar', 'warre', 'nucleus-box'],
      default: 'langstroth'
    },
    installedAt: { type: Date, default: Date.now },
    queenYear: { type: Number, min: 2015, max: 2100 },
    useForPollination: { type: Boolean, default: false },
    status: {
      type: String,
      enum: ['active', 'inactive', 'quarantined', 'lost'],
      default: 'active',
      index: true
    },
    notes: { type: String, trim: true }
  },
  { timestamps: true }
);

HiveSchema.index({ apiary: 1, tag: 1 }, { unique: true });

module.exports = mongoose.model('Hive', HiveSchema);
