// A Dream Trip = a named trip plan: a title, the countries it covers,
// and the user's own notes. Different from a favourite (which is one
// country saved with a short note): a trip can span several countries
// and is the thing the user plans, edits and deletes as a whole.
//
// Stored in MongoDB through this model. The API lives in routes/trips.js.
const mongoose = require('mongoose')

const tripSchema = new mongoose.Schema(
  {
    // Trip title, e.g. "Europe in spring". Required.
    title: { type: String, required: true, trim: true, maxlength: 120 },
    // 3-letter country codes in this trip, e.g. ["FRA", "ITA", "ESP"].
    countryCodes: {
      type: [String],
      default: [],
      set: (codes) =>
        (codes || []).map((c) => String(c).toUpperCase().trim()).filter(Boolean),
    },
    // Free-form planning notes for the trip.
    notes: { type: String, default: '', maxlength: 2000 },
  },
  {
    // Mongoose adds createdAt and updatedAt automatically.
    timestamps: true,
  },
)

module.exports = mongoose.model('Trip', tripSchema)
