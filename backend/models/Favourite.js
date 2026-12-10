// One saved dream trip = one country the user wants to visit.
// cca3 is the country's 3-letter code from the REST Countries API,
// e.g. "IND" for India, "JPN" for Japan. It is unique, so one country
// can only be saved once.
const mongoose = require('mongoose')

const favouriteSchema = new mongoose.Schema(
  {
    // 3-letter country code, e.g. "IND". Unique = no duplicates.
    cca3: { type: String, required: true, unique: true, uppercase: true, trim: true },
    // Country name as shown in the app, e.g. "India".
    name: { type: String, required: true, trim: true },
    // Flag image URL from the REST Countries API.
    flag: { type: String, default: '' },
    // Capital city, e.g. "New Delhi".
    capital: { type: String, default: '' },
    // Continent name, e.g. "Asia" (used for the colour badge).
    region: { type: String, default: '' },
    // The user's own note: why they want to go, e.g. "See the Taj Mahal!".
    note: { type: String, default: '', maxlength: 120 },
  },
  {
    // Mongoose adds createdAt and updatedAt automatically.
    timestamps: true,
  },
)

module.exports = mongoose.model('Favourite', favouriteSchema)
