// Routes for Dream Trips (trip plans).
// All data lives in MongoDB through the Trip model.
// Base path: /api/trips
const express = require('express')
const Trip = require('../models/Trip')

const router = express.Router()

// GET /api/trips — list every trip, newest first.
router.get('/', async (req, res) => {
  try {
    const trips = await Trip.find().sort({ createdAt: -1 })
    res.json(trips)
  } catch (err) {
    res.status(500).json({ error: 'Could not load trips.' })
  }
})

// POST /api/trips — create a new trip.
// Body: { title, countryCodes: ["FRA", "ITA"], notes }
router.post('/', async (req, res) => {
  try {
    const { title, countryCodes, notes } = req.body
    if (!title || !String(title).trim()) {
      return res.status(400).json({ error: 'title is required.' })
    }
    const trip = await Trip.create({ title, countryCodes, notes })
    res.status(201).json(trip)
  } catch (err) {
    res.status(500).json({ error: 'Could not save this trip.' })
  }
})

// GET /api/trips/:id — one trip by its MongoDB id.
router.get('/:id', async (req, res) => {
  try {
    const trip = await Trip.findById(req.params.id)
    if (!trip) return res.status(404).json({ error: 'Trip not found.' })
    res.json(trip)
  } catch (err) {
    res.status(404).json({ error: 'Trip not found.' })
  }
})

// PUT /api/trips/:id — replace a trip's title, countries and notes.
// Body: any of { title, countryCodes, notes }
router.put('/:id', async (req, res) => {
  try {
    const updates = {}
    if (req.body.title !== undefined) updates.title = req.body.title
    if (req.body.countryCodes !== undefined) updates.countryCodes = req.body.countryCodes
    if (req.body.notes !== undefined) updates.notes = req.body.notes
    if (updates.title !== undefined && !String(updates.title).trim()) {
      return res.status(400).json({ error: 'title cannot be empty.' })
    }
    const updated = await Trip.findByIdAndUpdate(req.params.id, updates, {
      new: true, // return the updated trip, not the old one
      runValidators: true,
    })
    if (!updated) return res.status(404).json({ error: 'Trip not found.' })
    res.json(updated)
  } catch (err) {
    res.status(404).json({ error: 'Trip not found.' })
  }
})

// DELETE /api/trips/:id — remove one trip.
router.delete('/:id', async (req, res) => {
  try {
    const removed = await Trip.findByIdAndDelete(req.params.id)
    if (!removed) return res.status(404).json({ error: 'Trip not found.' })
    res.json({ message: 'Trip removed.', id: removed._id })
  } catch (err) {
    res.status(404).json({ error: 'Trip not found.' })
  }
})

module.exports = router
