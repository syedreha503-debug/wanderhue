// WanderHue backend — Node + Express + MongoDB (Mongoose).
// It only stores user data: dream trips (favourite countries) and trip
// plans. All country data (names, flags, capitals, places, dishes...)
// lives in the frontend's embedded datasets in src/data/ and is served
// by the FastAPI data API (see ../backend-fastapi/) — this server does
// not serve country data.
//
// How to run:
//   1. Copy .env.example to .env and fill in your MONGODB_URI.
//   2. npm install
//   3. npm start          (or: npm run dev, to restart on file changes)
//
// If MONGODB_URI is missing (or MongoDB is unreachable), the server still
// starts, but /api/favourites and /api/trips answer with 503 and the
// frontend falls back to browser localStorage. /api/health always answers
// and reports the database status honestly.
require('dotenv').config()
const express = require('express')
const cors = require('cors')
const mongoose = require('mongoose')
const favouritesRouter = require('./routes/favourites')
const tripsRouter = require('./routes/trips')

// Settings from environment variables (see .env.example).
// PORT defaults to 5000; MONGODB_URI has no default — without it,
// there is no database to connect to, and we say so honestly.
const PORT = process.env.PORT || 5000
const MONGODB_URI = process.env.MONGODB_URI || ''

const app = express()

// Let the frontend (a different origin in development) talk to this API.
app.use(cors())
// Read JSON bodies, e.g. { cca3: "IND", name: "India" }.
app.use(express.json())

// Health check: tells you if the server is up and if MongoDB is connected.
// Example answer: { status: "ok", database: "connected" }
app.get('/api/health', (req, res) => {
  const connected = mongoose.connection.readyState === 1
  res.json({
    status: 'ok',
    database: connected ? 'connected' : 'not connected',
    message: connected
      ? 'MongoDB is connected.'
      : 'No database yet. Set MONGODB_URI in .env (see README) to go live.',
  })
})

// Dream trips and trip plans live under /api/favourites and /api/trips —
// but only when MongoDB is up. Without a database, answer 503 so the
// frontend knows to use localStorage.
function requireDb(req, res, next) {
  if (mongoose.connection.readyState !== 1) {
    return res.status(503).json({
      error: 'Database not connected. Set MONGODB_URI in .env (see README).',
    })
  }
  next()
}
app.use('/api/favourites', requireDb, favouritesRouter)
app.use('/api/trips', requireDb, tripsRouter)

// Anything else: a friendly 404.
app.use((req, res) => {
  res.status(404).json({ error: 'Not found. Try GET /api/health.' })
})

// Connect to MongoDB first, then start listening.
// If the connection fails we still start the server (so /api/health can
// report the problem), but favourites stay unavailable until it is fixed.
async function start() {
  if (MONGODB_URI) {
    try {
      await mongoose.connect(MONGODB_URI)
      console.log('✅ Connected to MongoDB')
    } catch (err) {
      console.error('⚠️  Could not connect to MongoDB:', err.message)
      console.error('   The server will still run, but /api/favourites and /api/trips will answer 503.')
    }
  } else {
    console.log('⚠️  No MONGODB_URI set — running without a database.')
    console.log('   Copy backend/.env.example to backend/.env and add your connection string.')
  }

  app.listen(PORT, () => {
    console.log(`🌍 WanderHue backend listening on http://localhost:${PORT}`)
    console.log(`   Health check: http://localhost:${PORT}/api/health`)
  })
}

start()
