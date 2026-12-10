// Runtime data — the big datasets live on the wanderhue-data
// project as .gz files and are fetched at startup. This keeps the
// frontend deploy small (the Vercel deploy inlines source files and
// the files are ~320 KB raw).
//
// If the fetch fails (it should not — the data project is on the same
// Vercel CDN as the site), the app falls back SILENTLY to the small
// embedded files: countries-compact.json (all 250 countries, list
// fields) for the list, and empty places/dishes/did-you-know (those
// sections simply hide). There is no error state and no "try again"
// anywhere — a failed fetch just means a quieter page.
//
// The data URL is set at build time via VITE_DATA_URL (.env.production
// in the deploy); it defaults to the live data project.
import countriesCompact from '../data/countries-compact.json'

const DATA_URL = (import.meta.env.VITE_DATA_URL || 'https://wanderhue-data.vercel.app').replace(
  /\/$/,
  '',
)

let loaded = null // { countries, placesFull, dishesFull, didYouKnow, placeCoords } once fetched
let loadingPromise = null

// Fetch one .gz file and gunzip it in the browser. Null on any failure.
async function fetchGz(name) {
  const res = await fetch(`${DATA_URL}/${name}`, { signal: AbortSignal.timeout(8000) })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  const buf = await res.arrayBuffer()
  const stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))
  return JSON.parse(await new Response(stream).text())
}

// One silent retry, so a single dropped request never leaves the
// app without its data.
async function fetchWithRetry(name) {
  try {
    return await fetchGz(name)
  } catch {
    await new Promise((r) => setTimeout(r, 800))
    try {
      return await fetchGz(name)
    } catch {
      return null
    }
  }
}

// Load all four datasets in parallel. Safe to call many times —
// the fetch only ever runs once, and every caller shares the result.
export function initData() {
  if (loaded) return Promise.resolve(loaded)
  if (loadingPromise) return loadingPromise
  loadingPromise = (async () => {
    const [countries, placesFull, dishesFull, didYouKnow, placeCoords] = await Promise.all([
      fetchWithRetry('countries.json.gz'),
      fetchWithRetry('places-full.json.gz'),
      fetchWithRetry('dishes-full.json.gz'),
      fetchWithRetry('did-you-know.json.gz'),
      fetchWithRetry('place-coords.json.gz'),
    ])
    loaded = {
      countries:
        Array.isArray(countries) && countries.length > 0 ? countries : countriesCompact,
      placesFull: placesFull && typeof placesFull === 'object' ? placesFull : {},
      dishesFull: dishesFull && typeof dishesFull === 'object' ? dishesFull : {},
      didYouKnow: didYouKnow && typeof didYouKnow === 'object' ? didYouKnow : {},
      placeCoords: placeCoords && typeof placeCoords === 'object' ? placeCoords : {},
    }
    return loaded
  })()
  return loadingPromise
}

// Synchronous readers. Before initData() resolves they return the
// embedded fallback, so the first paint is never blocked.
export function getCountries() {
  return loaded ? loaded.countries : countriesCompact
}

export function getPlacesFull() {
  return loaded ? loaded.placesFull : {}
}

export function getDishesFull() {
  return loaded ? loaded.dishesFull : {}
}

export function getDidYouKnow() {
  return loaded ? loaded.didYouKnow : {}
}

// Place coordinates for the 3D globe: { CCA3: "lat,lon;lat,lon;;…" },
// one "lat,lon" per place in places-full.json order (empty = unknown,
// the globe then spreads those pins around the country centre).
export function getPlaceCoords() {
  return loaded ? loaded.placeCoords : {}
}
