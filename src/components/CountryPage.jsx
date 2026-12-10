// CountryPage — the country, told in the client's exact order:
//   (a) big picture of the famous place, name overlaid
//   (b) tourist places, large photos with name + one-line fact
//   (c) dishes, max 3–4 with photos (whole section omitted when none)
//   (d) description LAST — the facts grid
//   (e) did you know
//   (f) open this country in Google Maps
// Missing data is hidden gracefully; nothing here ever shows an
// error or a "try again".
import { useEffect, useState } from 'react'
import Img from './Img.jsx'
import { NEUTRAL_FALLBACK, commonsUrl, dishesOf, formatNumber, placesOf } from '../lib/data.js'
import { backendStatus, getNotes, saveNote } from '../api-client.js'

function Section({ numeral, title, children }) {
  return (
    <section className="country-section">
      <div className="section-label">
        <span className="num">{numeral}</span>
        <h2>{title}</h2>
        <span className="line" aria-hidden="true" />
      </div>
      {children}
    </section>
  )
}

function Heart({ filled }) {
  return (
    <svg viewBox="0 0 24 24" fill={filled ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path
        d="M12 21 C 7 16.5, 3 13.2, 3 9.3 C 3 6.4, 5.2 4.5, 7.7 4.5 C 9.4 4.5, 11 5.6, 12 7.1 C 13 5.6, 14.6 4.5, 16.3 4.5 C 18.8 4.5, 21 6.4, 21 9.3 C 21 13.2, 17 16.5, 12 21 Z"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function MapPin() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M12 21 C 12 21, 5 15.5, 5 10 A 7 7 0 0 1 19 10 C 19 15.5, 12 21, 12 21 Z" strokeLinejoin="round" />
      <circle cx="12" cy="10" r="2.4" />
    </svg>
  )
}

export default function CountryPage({ country, saved, onToggleSave, onBack }) {
  const code = (country.cca3 || '').toUpperCase()
  // Full places/dishes come from the complete embedded datasets
  // (api-client's fallback only carries the 38-country files).
  const places = placesOf(code).slice(0, 5)
  const dishes = dishesOf(code).slice(0, 4)

  // (a) Hero picture: Pinterest photo of the famous place when we
  // have one, else the first place's photo, else a neutral clouds
  // photograph. The Img chain hides itself only if all three fail.
  const heroSrcs = []
  if (country.hero && country.hero.url) heroSrcs.push(country.hero.url)
  if (places.length > 0) heroSrcs.push(commonsUrl(places[0].i, 1200))
  heroSrcs.push(NEUTRAL_FALLBACK)
  const heroPlaceName = (country.hero && country.hero.place) || (places.length > 0 ? places[0].n : '')

  // Traveller notes only exist when the FastAPI backend is configured;
  // without it the box is simply not shown.
  const [notesOn, setNotesOn] = useState(false)
  const [noteText, setNoteText] = useState('')
  const [noteSaved, setNoteSaved] = useState(false)
  useEffect(() => {
    if (!backendStatus().fastapi) return
    setNotesOn(true)
    let live = true
    getNotes(code).then((list) => {
      if (live && Array.isArray(list) && list.length > 0) {
        setNoteText(list[0].text || '')
      }
    })
    return () => { live = false }
  }, [code])

  const saveNoteText = async () => {
    if (!noteText.trim()) return
    const savedNote = await saveNote(code, noteText)
    if (savedNote) {
      setNoteSaved(true)
      setTimeout(() => setNoteSaved(false), 2500)
    }
  }

  const facts = []
  if (country.capital) facts.push(['Capital', country.capital])
  if (country.population !== null && country.population !== undefined) {
    facts.push(['Population', `${formatNumber(country.population)} people`])
  }
  if (country.area !== null && country.area !== undefined) {
    facts.push(['Area', `${formatNumber(country.area)} km²`])
  }
  if (country.languages && country.languages.length > 0) {
    facts.push(['Languages', country.languages.join(', ')])
  }
  if (country.currencies && country.currencies.length > 0) {
    facts.push(['Currency', country.currencies.join(', ')])
  }
  if (country.region) facts.push(['Region', country.region])
  if (country.subregion) facts.push(['Subregion', country.subregion])

  return (
    <article>
      <button type="button" className="back-link" onClick={onBack}>
        &larr; All countries
      </button>

      {/* (a) The famous place, big, with the name overlaid */}
      <header className="country-hero">
        <Img srcs={heroSrcs} alt={heroPlaceName ? `${heroPlaceName}, ${country.name}` : country.name} className="hero-photo" eager />
        <div className="hero-shade" aria-hidden="true" />
        <button
          type="button"
          className={`hero-save${saved ? ' saved' : ''}`}
          aria-pressed={saved}
          onClick={() => onToggleSave(country)}
        >
          <Heart filled={saved} />
          {saved ? 'Saved' : 'Save journey'}
        </button>
        <div className="hero-text">
          {heroPlaceName ? <p className="hero-place">{heroPlaceName}</p> : null}
          <h1>{country.name}</h1>
          <p className="hero-sub">
            {country.capital ? `${country.capital} · ` : ''}
            {country.region}
            {country.subregion ? `, ${country.subregion}` : ''}
          </p>
        </div>
      </header>

      <div className="country-body">
        {/* (b) Tourist places */}
        {places.length > 0 ? (
          <Section numeral="I." title="Places to stand in awe of">
            {places.map((place) => (
              <figure className="place" key={place.n}>
                <Img
                  srcs={[commonsUrl(place.i, 1000), NEUTRAL_FALLBACK]}
                  alt={place.n}
                  className="place-photo"
                />
                <figcaption>
                  <div className="place-name">{place.n}</div>
                  {place.f || place.d ? <p className="place-fact">{place.f || place.d}</p> : null}
                </figcaption>
              </figure>
            ))}
          </Section>
        ) : null}

        {/* (c) Dishes — omitted entirely when the country has none */}
        {dishes.length > 0 ? (
          <Section numeral="II." title="What to eat">
            <div className="dish-grid">
              {dishes.map((dish) => (
                <figure className="dish" key={dish.n}>
                  <Img
                    srcs={[commonsUrl(dish.i, 600), NEUTRAL_FALLBACK]}
                    alt={dish.n}
                    className="dish-photo"
                  />
                  <figcaption>
                    <div className="dish-name">{dish.n}</div>
                    {dish.d ? <p className="dish-desc">{dish.d}</p> : null}
                  </figcaption>
                </figure>
              ))}
            </div>
          </Section>
        ) : null}

        {/* (d) Description LAST — the facts */}
        {facts.length > 0 ? (
          <Section numeral="III." title={`About ${country.name}`}>
            <dl className="facts">
              {facts.map(([label, value]) => (
                <div className="fact" key={label}>
                  <dt>{label}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </Section>
        ) : null}

        {/* (e) Did you know */}
        {country.didYouKnow ? (
          <Section numeral="IV." title="Did you know">
            <blockquote className="dyk">
              <span className="dyk-mark" aria-hidden="true">&ldquo;</span>
              <p>{country.didYouKnow}</p>
            </blockquote>
          </Section>
        ) : null}

        {/* (f) Google Maps */}
        {country.maps ? (
          <section className="country-section">
            <a
              className="maps-link"
              href={country.maps}
              target="_blank"
              rel="noreferrer"
            >
              <MapPin />
              Open this country in Google Maps
            </a>

            {notesOn ? (
              <div className="note-box">
                <textarea
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  onBlur={saveNoteText}
                  placeholder={`A note to yourself about ${country.name}…`}
                  aria-label={`A note to yourself about ${country.name}`}
                />
                <p className="note-hint">Notes are saved to the travel journal when the backend is connected.</p>
                {noteSaved ? <p className="note-saved">Note saved.</p> : null}
              </div>
            ) : null}
          </section>
        ) : null}
      </div>
    </article>
  )
}
