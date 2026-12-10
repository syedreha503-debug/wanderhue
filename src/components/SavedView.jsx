// SavedView — the dream trips: every country the traveller saved,
// with its flag, name and capital, ready to open again.
import Img from './Img.jsx'
import { flagUrl } from '../lib/data.js'

export default function SavedView({ favourites, countries, onOpen, onRemove, onBrowse }) {
  const cca2ByCode = {}
  for (const c of countries || []) cca2ByCode[c.cca3] = c.cca2
  return (
    <div>
      <div className="saved-head">
        <h1>Saved journeys</h1>
        <p>
          {favourites.length === 0
            ? 'Nothing saved yet — every country you keep is waiting here.'
            : `${favourites.length} ${favourites.length === 1 ? 'country' : 'countries'} kept for the road ahead.`}
        </p>
      </div>

      {favourites.length === 0 ? (
        <div className="saved-empty">
          Your journeys list is empty.
          <button type="button" onClick={onBrowse}>Browse all countries</button>
        </div>
      ) : (
        <div className="country-list">
          {favourites.map((fav) => (
            <div
              className="country-row"
              key={fav.cca3}
              role="button"
              tabIndex={0}
              onClick={() => onOpen(fav.cca3)}
              onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpen(fav.cca3) } }}
            >
              <Img
                srcs={[fav.flag, flagUrl(cca2ByCode[fav.cca3] || '', 40)]}
                alt={`Flag of ${fav.name}`}
                className="row-flag"
              />
              <div className="row-main">
                <div className="row-name">{fav.name}</div>
                <div className="row-sub">
                  {fav.capital ? `${fav.capital} · ` : ''}
                  {fav.region || ''}
                </div>
              </div>
              <button
                type="button"
                className="search-clear"
                onClick={(e) => { e.stopPropagation(); onRemove(fav) }}
              >
                Remove
              </button>
              <span className="row-arrow" aria-hidden="true">&rsaquo;</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
