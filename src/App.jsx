// WanderHue — rebuilt as a travel journal, not a map.
// No world map anywhere. The home page is a magazine masthead, a
// "globe filled with places images" hero, one fast search, and ONE
// single list of all 250 countries grouped by continent. Every row
// shows its flag. Tapping a row opens the country page, told in the
// client's exact order: famous place, places, dishes,
// facts last, did-you-know, Google Maps.
//
// All data comes from the wanderhue-data project (fetched at startup
// by api-client.js), with the small embedded files as a silent
// fallback. No live network calls for data beyond that one fetch, no
// error states, no "try again" anywhere.
import { useEffect, useMemo, useRef, useState } from 'react'
import { fetchCountries, fetchCountry, getFavourites, removeFavourite, saveFavourite } from './api-client.js'
import { dishesOf, placesOf } from './lib/data.js'
import Logo from './components/Logo.jsx'
import Hero from './components/Hero.jsx'
import CountryList from './components/CountryList.jsx'
import CountryPage from './components/CountryPage.jsx'
import SavedView from './components/SavedView.jsx'
import MenuBar from './components/MenuBar.jsx'
import GlobePopup from './components/GlobePopup.jsx'

// 150ms debounce — the old search felt laggy; this one filters an
// in-memory list, so results feel instant.
const SEARCH_DEBOUNCE_MS = 150

function SearchIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20 L 16.5 16.5" strokeLinecap="round" />
    </svg>
  )
}

export default function App() {
  // All 250 countries (embedded data via api-client).
  const [countries, setCountries] = useState([])
  // Which screen: 'home' | 'country' | 'saved'.
  const [view, setView] = useState('home')
  // The fully-loaded country on the country page (null = none open).
  const [detail, setDetail] = useState(null)

  // Search: what the user typed vs what the list actually filters on
  // (debounced, so typing never stutters the list).
  const [searchInput, setSearchInput] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const searchTimer = useRef(null)

  // Saved dream trips (localStorage when no MERN backend is set).
  const [favourites, setFavourites] = useState([])

  // The 3D earth welcome popup: true when it is open.
  const [globe, setGlobe] = useState(false)
  // Which menu section is current: 'home' | 'list' | 'saved'.
  const [section, setSection] = useState('home')
  const searchInputRef = useRef(null)
  const welcomeShownRef = useRef(false)

  // Welcome popup: the 3D earth greets the traveller when the site
  // opens, once per browser session — never an ad, one tap to dismiss.
  useEffect(() => {
    let timer = null
    try {
      if (!sessionStorage.getItem('wanderhue:welcomed')) {
        timer = setTimeout(() => {
          welcomeShownRef.current = true
          setGlobe(true)
        }, 400)
      }
    } catch {
      // Storage blocked — the welcome simply never shows.
    }
    return () => {
      if (timer) clearTimeout(timer)
    }
  }, [])

  const closeGlobe = () => {
    if (welcomeShownRef.current) {
      try {
        sessionStorage.setItem('wanderhue:welcomed', '1')
      } catch {
        // ignore
      }
      welcomeShownRef.current = false
    }
    setGlobe(false)
  }

  useEffect(() => {
    let cancelled = false
    fetchCountries().then((list) => {
      if (!cancelled) setCountries(list)
    })
    getFavourites().then((list) => {
      if (!cancelled) setFavourites(Array.isArray(list) ? list : [])
    })
    return () => { cancelled = true }
  }, [])

  // Debounce the search input.
  useEffect(() => {
    if (searchTimer.current) clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => setSearchQuery(searchInput.trim()), SEARCH_DEBOUNCE_MS)
    return () => { if (searchTimer.current) clearTimeout(searchTimer.current) }
  }, [searchInput])

  // Client-side filter over the in-memory list — instant.
  const filtered = useMemo(() => {
    const q = searchQuery.toLowerCase()
    if (!q) return countries
    return countries.filter(
      (c) =>
        (c.name || '').toLowerCase().includes(q) ||
        (c.capital || '').toLowerCase().includes(q) ||
        (c.region || '').toLowerCase().includes(q) ||
        (c.subregion || '').toLowerCase().includes(q),
    )
  }, [countries, searchQuery])
  const searching = searchQuery.length > 0

  const savedCodes = useMemo(
    () => new Set(favourites.map((f) => (f.cca3 || '').toUpperCase())),
    [favourites],
  )

  const openCountry = async (cca3) => {
    const full = await fetchCountry(cca3)
    if (full) {
      setDetail(full)
      setView('country')
      window.scrollTo({ top: 0 })
    }
  }

  const goHome = () => {
    setView('home')
    setDetail(null)
    window.scrollTo({ top: 0 })
  }

  const goList = () => {
    setView('home')
    setDetail(null)
    setTimeout(() => {
      document.getElementById('the-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }, 80)
  }

  const focusSearch = () => {
    setView('home')
    setDetail(null)
    setTimeout(() => {
      document.getElementById('the-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      searchInputRef.current?.focus({ preventScroll: true })
    }, 80)
  }

  // The menu follows the reader: on the home view, "Home" is current
  // at the top and "The List" once the list is scrolled into view.
  useEffect(() => {
    if (view === 'saved') {
      setSection('saved')
      return
    }
    if (view === 'country') {
      setSection('list')
      return
    }
    const update = () => {
      const el = document.getElementById('the-list')
      setSection(el && el.getBoundingClientRect().top <= 140 ? 'list' : 'home')
    }
    update()
    window.addEventListener('scroll', update, { passive: true })
    return () => window.removeEventListener('scroll', update)
  }, [view])

  const toggleSave = async (country) => {
    const code = (country.cca3 || '').toUpperCase()
    if (savedCodes.has(code)) {
      await removeFavourite(code)
      setFavourites((list) => list.filter((f) => (f.cca3 || '').toUpperCase() !== code))
    } else {
      const saved = await saveFavourite(country)
      if (saved) setFavourites((list) => [...list, saved])
    }
  }

  const removeSaved = async (fav) => {
    await removeFavourite(fav.cca3)
    setFavourites((list) => list.filter((f) => (f.cca3 || '').toUpperCase() !== (fav.cca3 || '').toUpperCase()))
  }

  // Totals for the hero stats.
  const totalPlaces = useMemo(() => {
    let n = 0
    for (const c of countries) n += placesOf(c.cca3).length
    return n
  }, [countries])
  const totalDishes = useMemo(() => {
    let n = 0
    for (const c of countries) n += dishesOf(c.cca3).length
    return n
  }, [countries])

  return (
    <div className="shell shell-wide">
      <header className="masthead">
        <div className="masthead-top">
          <span className="dateline">A travel journal &middot; Est. 2026</span>
          <span className="edition">250 countries &middot; One list</span>
        </div>
        <Logo />
        <MenuBar
          section={section}
          savedCount={favourites.length}
          onHome={goHome}
          onList={goList}
          onSaved={() => { setView('saved'); setDetail(null); window.scrollTo({ top: 0 }) }}
          onSearch={focusSearch}
        />
      </header>

      {view === 'country' && detail ? (
        <CountryPage
          country={detail}
          saved={savedCodes.has((detail.cca3 || '').toUpperCase())}
          onToggleSave={toggleSave}
          onBack={goHome}
        />
      ) : view === 'saved' ? (
        <SavedView
          favourites={favourites}
          countries={countries}
          onOpen={openCountry}
          onRemove={removeSaved}
          onBrowse={goHome}
        />
      ) : (
        <main>
          <Hero
            totalCountries={countries.length}
            totalPlaces={totalPlaces}
            totalDishes={totalDishes}
          />

          <div className="search-block" id="the-list">
            <div className="search-row">
              <SearchIcon />
              <input
                ref={searchInputRef}
                type="search"
                className="search-input"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search 250 countries…"
                aria-label="Search countries"
              />
              {searchInput ? (
                <button type="button" className="search-clear" onClick={() => setSearchInput('')}>
                  Clear
                </button>
              ) : null}
            </div>
            <div className="search-meta">
              <span>
                {searching ? (
                  <>Showing <b>{filtered.length}</b> {filtered.length === 1 ? 'match' : 'matches'} for &ldquo;{searchQuery}&rdquo;</>
                ) : (
                  <>The whole world, <b>{countries.length} countries</b>, grouped by continent</>
                )}
              </span>
              <span>Tap a country to open its story</span>
            </div>
          </div>

          <CountryList
            countries={filtered}
            searching={searching}
            savedCodes={savedCodes}
            onOpen={openCountry}
            onToggleSave={toggleSave}
          />
        </main>
      )}

      <footer className="colophon">
        <span className="word">WanderHue</span>
        <span>Places &amp; dishes &middot; from the open commons</span>
        <span>Travel slowly</span>
      </footer>

      {globe ? (
        <GlobePopup onClose={closeGlobe} />
      ) : null}
    </div>
  )
}
