// WanderHue API client — the ONE module the frontend uses to talk to
// the backends. The frontend agent imports these functions as-is;
// App.jsx does not need to know which backend (if any) is running.
//
// Two backends, two addresses (set in the project-root .env):
//   VITE_FASTAPI_URL  the FastAPI data API  (countries, search, notes)
//                     e.g. http://localhost:8000
//   VITE_MERN_URL     the Express/MongoDB API (favourites, trips)
//                     e.g. http://localhost:5000
//                     (VITE_API_URL is also accepted — it is what the
//                     older code in src/api.js used.)
//
// With no backend configured — or when a backend is unreachable — every
// function falls back SILENTLY and returns usable data:
//   reads  -> the embedded datasets in src/data/ (real data, same files
//             the FastAPI service reads)
//   favourites / trips -> browser localStorage (same keys App.jsx uses)
// Nothing here ever throws to the UI. A failed backend just means the
// local copy is used instead.
//
// NOTE on the embedded fallback: the four big datasets live on the
// wanderhue-data project and are fetched at startup (runtime-data.js
// initData). When the fetch has not resolved — or if it ever fails —
// the app falls back to countries-compact.json (all 250 countries,
// list fields) and empty places/dishes/did-you-know, so the list
// still works and the missing sections simply hide. The FastAPI
// service serves the same full datasets as soon as its URL is set.
import heroImagesData from './data/hero-images.json'
import {
  getCountries,
  getDidYouKnow,
  getDishesFull,
  getPlacesFull,
  initData,
} from './lib/runtime-data.js'

const FASTAPI_URL = (import.meta.env.VITE_FASTAPI_URL || '').replace(/\/$/, '')
const MERN_URL =
  (import.meta.env.VITE_MERN_URL || import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

// Give up on a backend quickly (5s) so a dead server never hangs the UI.
async function getJson(url) {
  const res = await fetch(url, { signal: AbortSignal.timeout(5000) })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

async function sendJson(url, method, body) {
  const res = await fetch(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(5000),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

// ---------------------------------------------------------------------------
// Embedded-data helpers (the fallback when the FastAPI service is absent).
// These build exactly the shapes the FastAPI endpoints return.
// ---------------------------------------------------------------------------
function flagUrl(country) {
  const cca2 = (country.cca2 || '').toLowerCase()
  return cca2 ? `https://flagcdn.com/w320/${cca2}.png` : ''
}

function compactCountry(country) {
  return {
    cca3: country.cca3,
    cca2: country.cca2,
    name: country.name,
    capital: country.capital,
    region: country.region,
    subregion: country.subregion,
    population: country.population,
    area: country.area,
    languages: country.languages || [],
    currencies: country.currencies || [],
    continents: country.continents || [],
    maps: country.maps,
    flag: flagUrl(country),
  }
}

function fullCountry(country) {
  const code = (country.cca3 || '').toUpperCase()
  return {
    ...compactCountry(country),
    hero: heroImagesData[code] || null,
    places: getPlacesFull()[code] || [],
    dishes: getDishesFull()[code] || [],
    didYouKnow: getDidYouKnow()[code] || null,
  }
}

function findEmbedded(cca3) {
  return getCountries().find((c) => (c.cca3 || '').toUpperCase() === (cca3 || '').toUpperCase())
}

// ---------------------------------------------------------------------------
// Countries + search (FastAPI data API, embedded fallback)
// ---------------------------------------------------------------------------

// Every country, compact (facts + flag). Sorted A–Z by name.
export async function fetchCountries() {
  await initData()
  if (FASTAPI_URL) {
    try {
      const list = await getJson(`${FASTAPI_URL}/api/countries?limit=250`)
      if (Array.isArray(list) && list.length > 0) return list
    } catch {
      // Backend unreachable — fall through to the embedded data.
    }
  }
  return [...getCountries()]
    .sort((a, b) => (a.name || '').localeCompare(b.name || ''))
    .map(compactCountry)
}

// One country, complete: facts + hero + places + dishes + did-you-know
// + Google Maps link. Returns null when the code does not exist.
export async function fetchCountry(cca3) {
  const code = (cca3 || '').toUpperCase()
  await initData()
  if (FASTAPI_URL) {
    try {
      return await getJson(`${FASTAPI_URL}/api/countries/${code}`)
    } catch {
      // Fall through to the embedded data.
    }
  }
  const country = findEmbedded(code)
  return country ? fullCountry(country) : null
}

// Search countries by name or capital (server-side when FastAPI is up,
// otherwise the same match over the embedded list). Returns [] for an
// empty query.
export async function searchCountries(q) {
  const query = (q || '').trim()
  if (!query) return []
  await initData()
  if (FASTAPI_URL) {
    try {
      return await getJson(`${FASTAPI_URL}/api/search?q=${encodeURIComponent(query)}`)
    } catch {
      // Fall through to the embedded data.
    }
  }
  const needle = query.toLowerCase()
  return getCountries()
    .filter(
      (c) =>
        (c.name || '').toLowerCase().includes(needle) ||
        (c.capital || '').toLowerCase().includes(needle),
    )
    .map(compactCountry)
}

// ---------------------------------------------------------------------------
// Favourites / Dream Trips (MERN API, localStorage fallback)
// ---------------------------------------------------------------------------
const FAVOURITES_KEY = 'wanderhue:favourites'
const TRIPS_KEY = 'wanderhue:trips'

function loadLocal(key) {
  try {
    const raw = localStorage.getItem(key)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

function saveLocal(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Storage full or blocked — the in-memory copy still works.
  }
}

// Turn whatever the UI hands us (a full country object, or an already
// shaped favourite) into the favourite shape the backend stores:
// { cca3, name, flag, capital, region, note }.
export function toFavourite(country) {
  if (!country) return null
  const cca3 = (country.cca3 || '').toUpperCase()
  if (!cca3) return null
  const name = country.name?.common || country.name || ''
  const flag = country.flags?.png || country.flag || flagUrl(country)
  const capital = Array.isArray(country.capital)
    ? country.capital[0] || ''
    : country.capital || ''
  // Continent label: the API region "Americas" splits by subregion.
  let region = country.region || ''
  if (region === 'Americas') {
    region = (country.subregion || '').startsWith('South') ? 'South America' : 'North America'
  } else if (region === 'Antarctic') {
    region = 'Antarctica'
  }
  return { cca3, name, flag, capital, region, note: country.note || '' }
}

// All saved dream trips, newest first.
export async function getFavourites() {
  if (MERN_URL) {
    try {
      const list = await getJson(`${MERN_URL}/api/favourites`)
      if (Array.isArray(list)) return list
    } catch {
      // Fall through to localStorage.
    }
  }
  return loadLocal(FAVOURITES_KEY)
}

// Save one country as a dream trip. Returns the saved favourite.
export async function saveFavourite(country) {
  const fav = toFavourite(country)
  if (!fav) return null
  if (MERN_URL) {
    try {
      return await sendJson(`${MERN_URL}/api/favourites`, 'POST', fav)
    } catch {
      // Fall through to localStorage.
    }
  }
  const list = loadLocal(FAVOURITES_KEY)
  if (!list.some((f) => f.cca3 === fav.cca3)) {
    list.push(fav)
    saveLocal(FAVOURITES_KEY, list)
  }
  return fav
}

// Remove one dream trip. Accepts a country object or a "IND" code.
export async function removeFavourite(country) {
  const code = typeof country === 'string' ? country.toUpperCase() : (country?.cca3 || '').toUpperCase()
  if (!code) return false
  if (MERN_URL) {
    try {
      await sendJson(`${MERN_URL}/api/favourites/${code}`, 'DELETE')
    } catch {
      // Fall through to localStorage anyway — the local copy must go too.
    }
  }
  saveLocal(
    FAVOURITES_KEY,
    loadLocal(FAVOURITES_KEY).filter((f) => f.cca3 !== code),
  )
  return true
}

// ---------------------------------------------------------------------------
// Trips (MERN API, localStorage fallback)
// A trip is { id?, title, countryCodes: ["FRA", "ITA"], notes }.
// ---------------------------------------------------------------------------

// All trips, newest first.
export async function getTrips() {
  if (MERN_URL) {
    try {
      const list = await getJson(`${MERN_URL}/api/trips`)
      if (Array.isArray(list)) return list
    } catch {
      // Fall through to localStorage.
    }
  }
  return loadLocal(TRIPS_KEY)
}

// Create a trip (no id) or update one (with id/_id). Returns the saved trip.
export async function saveTrip(trip) {
  if (!trip || !String(trip.title || '').trim()) return null
  const id = trip.id || trip._id
  const body = {
    title: trip.title,
    countryCodes: (trip.countryCodes || []).map((c) => String(c).toUpperCase()),
    notes: trip.notes || '',
  }
  if (MERN_URL) {
    try {
      return id
        ? await sendJson(`${MERN_URL}/api/trips/${id}`, 'PUT', body)
        : await sendJson(`${MERN_URL}/api/trips`, 'POST', body)
    } catch {
      // Fall through to localStorage.
    }
  }
  const list = loadLocal(TRIPS_KEY)
  if (id) {
    const i = list.findIndex((t) => (t.id || t._id) === id)
    const saved = { ...body, id }
    if (i >= 0) list[i] = saved
    else list.unshift(saved)
    saveLocal(TRIPS_KEY, list)
    return saved
  }
  const saved = { ...body, id: `local-${Date.now()}` }
  list.unshift(saved)
  saveLocal(TRIPS_KEY, list)
  return saved
}

// Delete a trip by id (or trip object). Returns true when done.
export async function removeTrip(trip) {
  const id = typeof trip === 'string' ? trip : trip?.id || trip?._id
  if (!id) return false
  if (MERN_URL && !String(id).startsWith('local-')) {
    try {
      await sendJson(`${MERN_URL}/api/trips/${id}`, 'DELETE')
    } catch {
      // Fall through to localStorage anyway.
    }
  }
  saveLocal(
    TRIPS_KEY,
    loadLocal(TRIPS_KEY).filter((t) => (t.id || t._id) !== id),
  )
  return true
}

// ---------------------------------------------------------------------------
// Traveller notes (FastAPI data API only — there is no local fallback
// for notes; without the FastAPI service, getNotes returns [] and
// saveNote returns null, silently.)
// ---------------------------------------------------------------------------

// All notes for one country, newest first.
export async function getNotes(cca3) {
  const code = (cca3 || '').toUpperCase()
  if (!code || !FASTAPI_URL) return []
  try {
    const list = await getJson(`${FASTAPI_URL}/api/notes?cca3=${code}`)
    return Array.isArray(list) ? list : []
  } catch {
    return []
  }
}

// Save a note on a country. Returns the saved note, or null when the
// FastAPI service is not reachable.
export async function saveNote(cca3, text) {
  const code = (cca3 || '').toUpperCase()
  if (!code || !String(text || '').trim() || !FASTAPI_URL) return null
  try {
    return await sendJson(`${FASTAPI_URL}/api/notes`, 'POST', { cca3: code, text: text.trim() })
  } catch {
    return null
  }
}

// Is any backend configured at all? (Useful for showing a "saved in
// this browser" hint vs a "synced" hint.)
export function backendStatus() {
  return { fastapi: FASTAPI_URL.length > 0, mern: MERN_URL.length > 0 }
}
