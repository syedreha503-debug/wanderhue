// CountryList — ONE single list of all 250 countries, grouped by
// continent inside that one list. No filters piled in with it.
// Every row shows the flag, the name, capital + region, and a small
// thumbnail of the country's famous place. Tapping a row opens it.
import Img from './Img.jsx'
import { CONTINENT_ORDER, commonsUrl, continentOf, firstPlace, flagUrl } from '../lib/data.js'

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

function CountryRow({ country, saved, onOpen, onToggleSave }) {
  const place = firstPlace(country.cca3)
  const thumb = place ? commonsUrl(place.i, 200) : ''
  return (
    <div className="country-row" role="button" tabIndex={0}
      onClick={() => onOpen(country.cca3)}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpen(country.cca3) } }}
    >
      <Img
        srcs={[flagUrl(country.cca2, 40), flagUrl(country.cca2, 80)]}
        alt={`Flag of ${country.name}`}
        className="row-flag"
      />
      <div className="row-main">
        <div className="row-name">{country.name}</div>
        <div className="row-sub">
          {country.capital ? `${country.capital} · ` : ''}
          {country.region}
          {country.subregion ? ` — ${country.subregion}` : ''}
        </div>
      </div>
      {thumb ? (
        <Img srcs={[thumb]} alt={place ? place.n : ''} className="row-thumb" />
      ) : null}
      <button
        type="button"
        className={`row-save${saved ? ' saved' : ''}`}
        aria-label={saved ? `Remove ${country.name} from saved journeys` : `Save ${country.name} to your journeys`}
        aria-pressed={saved}
        onClick={(e) => { e.stopPropagation(); onToggleSave(country) }}
      >
        <Heart filled={saved} />
      </button>
      <span className="row-arrow" aria-hidden="true">&rsaquo;</span>
    </div>
  )
}

export default function CountryList({ countries, searching, savedCodes, onOpen, onToggleSave }) {
  // When a search is running, show flat results; otherwise the one
  // list grouped by continent.
  if (searching) {
    if (countries.length === 0) {
      return (
        <div className="country-list">
          <p className="no-results">No country answers to that name &mdash; try another spelling.</p>
        </div>
      )
    }
    return (
      <div className="country-list">
        {countries.map((c) => (
          <CountryRow key={c.cca3} country={c} saved={savedCodes.has(c.cca3)} onOpen={onOpen} onToggleSave={onToggleSave} />
        ))}
      </div>
    )
  }

  const groups = {}
  for (const c of countries) {
    const cont = continentOf(c)
    if (!groups[cont]) groups[cont] = []
    groups[cont].push(c)
  }

  return (
    <div className="country-list">
      {CONTINENT_ORDER.filter((cont) => groups[cont] && groups[cont].length > 0).map((cont) => (
        <section key={cont}>
          <div className="continent-head">
            <h2>{cont}</h2>
            <span className="rule" aria-hidden="true" />
            <span className="total">{groups[cont].length} {groups[cont].length === 1 ? 'country' : 'countries'}</span>
          </div>
          {groups[cont].map((c) => (
            <CountryRow key={c.cca3} country={c} saved={savedCodes.has(c.cca3)} onOpen={onOpen} onToggleSave={onToggleSave} />
          ))}
        </section>
      ))}
    </div>
  )
}
