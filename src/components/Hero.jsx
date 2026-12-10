// Hero — instead of a map, a "globe filled with places images": a
// circle of real, verified photographs from the embedded data, with a
// dashed orbit and a little plane circling it. Beside it, an editorial
// introduction and the journal's numbers.
import Img from './Img.jsx'
import { commonsUrl, placesOf } from '../lib/data.js'

// The globe is built from first-place photos of five countries whose
// images were HEAD-checked (all 200). The Img fallback chain still
// protects every cell if one ever fails to load.
const GLOBE_CODES = ['FRA', 'IND', 'JPN', 'ITA'] // the four quarters
const GLOBE_CENTRE = 'PER' // Machu Picchu, in the middle

function globeSrc(code) {
  const place = placesOf(code)[0]
  return place ? commonsUrl(place.i, 600) : ''
}

export default function Hero({ totalCountries, totalPlaces, totalDishes }) {
  const quarters = GLOBE_CODES.map(globeSrc)
  const centre = globeSrc(GLOBE_CENTRE)

  return (
    <section className="hero">
      <div>
        <p className="hero-kicker">A travel journal &middot; Vol. I &middot; The whole world</p>
        <h1>
          Every country on Earth, <em>one slow list</em> at a time.
        </h1>
        <p className="lede">
          No maps to spin, no filters to fight. WanderHue is a quiet
          wander through all 250 countries &mdash; the places worth
          standing in, the dishes worth tasting, and one thing you never knew. Scroll, pick a country, and go.
        </p>
        <div className="hero-stats">
          <div className="hero-stat">
            <b>{totalCountries}</b>
            <span>Countries</span>
          </div>
          <div className="hero-stat">
            <b>{totalPlaces.toLocaleString('en-IN')}</b>
            <span>Places to see</span>
          </div>
          <div className="hero-stat">
            <b>{totalDishes}</b>
            <span>Dishes to taste</span>
          </div>
        </div>
      </div>

      <div className="globe-wrap">
        <div className="globe-holder">
          <div className="globe" role="img" aria-label="A globe made of photographs of famous places around the world">
            <div className="globe-grid">
              {quarters.map((src, i) => (
                <div className="globe-cell" key={i}>
                  <Img srcs={[src]} alt="" eager />
                </div>
              ))}
            </div>
            <div className="globe-centre">
              <Img srcs={[centre]} alt="Machu Picchu, Peru" eager />
            </div>
          </div>
          <svg className="globe-orbit" viewBox="0 0 100 100" aria-hidden="true">
            <circle
              cx="50"
              cy="50"
              r="49"
              fill="none"
              stroke="var(--gold)"
              strokeWidth="0.45"
              strokeDasharray="0.6 2.2"
              strokeLinecap="round"
            />
            <g transform="translate(88 18) rotate(38)">
              <path d="M0 3 L 8 0 L 6 6 L 4 3.6 Z" fill="var(--accent)" />
            </g>
          </svg>
        </div>
        <p className="globe-caption">
          Paris &middot; Agra &middot; Fuji &middot; Rome &middot; and Machu Picchu at the heart
        </p>
      </div>
    </section>
  )
}
