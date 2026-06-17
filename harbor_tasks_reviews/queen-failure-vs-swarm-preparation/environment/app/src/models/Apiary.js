const mongoose = require('mongoose');

const treatmentThresholdsSchema = new mongoose.Schema(
  {
    varroaMitesPer100Bees: { type: Number, default: 3, min: 0 },
    minimumFoodStoresKg: { type: Number, default: 5, min: 0 },
    minimumBroodFrames: { type: Number, default: 3, min: 0 },
    beetleWatchCount: { type: Number, default: 20, min: 0 }
  },
  { _id: false }
);

const ApiarySchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true, unique: true },
    region: { type: String, required: true, trim: true },
    floralZone: {
      type: String,
      enum: ['mustard-belt', 'orchard-belt', 'urban-garden', 'forest-edge', 'mixed-crop'],
      required: true
    },
    pesticideAlertRadiusKm: { type: Number, default: 3, min: 0 },
    treatmentThresholds: { type: treatmentThresholdsSchema, default: () => ({}) },
    active: { type: Boolean, default: true }
  },
  { timestamps: true }
);

module.exports = mongoose.model('Apiary', ApiarySchema);
