// Routes for dream trips (favourites).
// All data lives in MongoDB through the Favourite model.
// Base path: /api/favourites
const express = require('express')
const Favourite = require('../models/Favourite')

const router = express.Router()

// GET /api/favourites — list every saved dream trip, newest first.
router.get('/', async (req, res) => {
  try {
    const favourites = await Favourite.find().sort({ createdAt: -1 })
    res.json(favourites)
  } catch (err) {
    res.status(500).json({ error: 'Could not load dream trips.' })
  }
})

// POST /api/favourites — save a new dream trip.
// Body: { cca3, name, flag, capital, region, note }
router.post('/', async (req, res) => {
  try {
    const { cca3, name, flag, capital, region, note } = req.body
    // A country code and a name are the minimum we need.
    if (!cca3 || !name) {
      return res.status(400).json({ error: 'cca3 and name are required.' })
    }
    // If this country is already saved, just return the saved copy.
    const existing = await Favourite.findOne({ cca3: cca3.toUpperCase() })
    if (existing) return res.status(200).json(existing)

    const favourite = await Favourite.create({ cca3, name, flag, capital, region, note })
    res.status(201).json(favourite)
  } catch (err) {
    res.status(500).json({ error: 'Could not save this dream trip.' })
  }
})

// PATCH /api/favourites/:cca3 — change the note on a saved dream trip.
// Body: { note }
router.patch('/:cca3', async (req, res) => {
  try {
    const updated = await Favourite.findOneAndUpdate(
      { cca3: req.params.cca3.toUpperCase() },
      { note: req.body.note || '' },
      { new: true }, // "new: true" returns the updated document, not the old one.
    )
    if (!updated) return res.status(404).json({ error: 'Dream trip not found.' })
    res.json(updated)
  } catch (err) {
    res.status(500).json({ error: 'Could not update the note.' })
  }
})

// DELETE /api/favourites/:cca3 — remove one dream trip.
router.delete('/:cca3', async (req, res) => {
  try {
    const removed = await Favourite.findOneAndDelete({
      cca3: req.params.cca3.toUpperCase(),
    })
    if (!removed) return res.status(404).json({ error: 'Dream trip not found.' })
    res.json({ message: 'Dream trip removed.', cca3: removed.cca3 })
  } catch (err) {
    res.status(500).json({ error: 'Could not remove this dream trip.' })
  }
})

module.exports = router
