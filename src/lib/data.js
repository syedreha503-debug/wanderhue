// Shared data helpers for the WanderHue frontend.
//
// NOTE on where the data comes from: the complete datasets —
// places-full.json (250 countries) and dishes-full.json (226
// countries) — live on the wanderhue-data project and are fetched at
// startup by runtime-data.js (initData). Nothing here imports the big
// files, so the frontend deploy stays small. Before the fetch
// resolves, placesOf/dishesOf return the embedded fallback (empty),
// and the UI hides those sections — no error, no retry. Nothing in
// src/data/ is modified; this only reads the finished files.

import { getDishesFull, getPlacesFull } from './runtime-data.js'

// A Wikimedia Commons photo, 600px wide (all filenames in the data are
// already URL-encoded).
export function commonsUrl(filename, width = 600) {
  if (!filename) return ''
  return `https://commons.wikimedia.org/wiki/Special:FilePath/${filename}?width=${width}`
}

// A neutral, verified fallback photograph (cumulus clouds) used only when
// every other source for an image has failed.
export const NEUTRAL_FALLBACK =
  'https://commons.wikimedia.org/wiki/Special:FilePath/Cumulus%20clouds%20in%20fair%20weather.jpeg?width=800'

// Flag of a country, small (flagcdn.com, verified loading).
export function flagUrl(cca2, width = 40) {
  const code = (cca2 || '').toLowerCase()
  return code ? `https://flagcdn.com/w${width}/${code}.png` : ''
}

// The single continent a country belongs to. countries.json already
// carries a clean continents[] list (North / South America split there).
// The embedded compact file omits continents[] to keep the deploy
// small, so the Americas split falls back to the subregion here.
export function continentOf(country) {
  const list = country.continents || []
  if (list.length > 0) return list[0]
  if ((country.region || '') === 'Americas') {
    return (country.subregion || '').startsWith('South') ? 'South America' : 'North America'
  }
  return country.region || 'Other'
}

// Display order for the continent sections of the list.
export const CONTINENT_ORDER = [
  'Africa',
  'Asia',
  'Europe',
  'North America',
  'South America',
  'Oceania',
  'Antarctica',
]

export function formatNumber(n) {
  if (n === null || n === undefined) return ''
  return new Intl.NumberFormat('en-IN').format(n)
}

// First (most famous) place of a country, for list thumbnails.
export function firstPlace(cca3) {
  const list = getPlacesFull()[(cca3 || '').toUpperCase()] || []
  return list.length > 0 ? list[0] : null
}

export function placesOf(cca3) {
  return getPlacesFull()[(cca3 || '').toUpperCase()] || []
}

export function dishesOf(cca3) {
  return getDishesFull()[(cca3 || '').toUpperCase()] || []
}
