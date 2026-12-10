// GlobePopup — the welcome popup: the 3D earth, spinning free,
// with the WanderHue name and what the site is for. Nothing else —
// no locations marked on the earth, no country to pick. Dismissible
// in every way (close button, "Start exploring", tap outside,
// Escape) — it never traps the user.
//
// If the earth texture ever fails to load, the popup silently shows
// the photo globe instead. No error, no "try again", ever.
import { useEffect, useState } from 'react'
import Globe from './Globe.jsx'
import Img from './Img.jsx'
import { commonsUrl, placesOf } from '../lib/data.js'

// The photo globe from the homepage, reused as the welcome fallback
// when the 3D texture cannot load.
function PhotoGlobe() {
  const codes = ['FRA', 'IND', 'JPN', 'ITA']
  const cells = codes.map((code) => {
    const place = placesOf(code)[0]
    return place ? commonsUrl(place.i, 600) : ''
  })
  const centre = placesOf('PER')[0]
  return (
    <div className="globe" role="img" aria-label="A globe made of photographs of famous places">
      <div className="globe-grid">
        {cells.map((src, i) => (
          <div className="globe-cell" key={i}>
            <Img srcs={[src]} alt="" eager />
          </div>
        ))}
      </div>
      <div className="globe-centre">
        <Img srcs={[centre ? commonsUrl(centre.i, 600) : '']} alt="Machu Picchu, Peru" eager />
      </div>
    </div>
  )
}

export default function GlobePopup({ onClose }) {
  const [texFailed, setTexFailed] = useState(false)
  const [size] = useState(() =>
    typeof window === 'undefined' ? 340 : Math.max(260, Math.min(340, window.innerWidth - 72)),
  )

  // Escape closes; the page behind cannot scroll while open.
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKey)
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = prev
    }
  }, [onClose])

  return (
    <div className="globe-overlay" onClick={onClose}>
      <div
        className="globe-panel"
        role="dialog"
        aria-modal="true"
        aria-label="Welcome to WanderHue"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" className="globe-close" onClick={onClose} aria-label="Close">
          &times;
        </button>

        <div className="globe-stage">
          {texFailed ? (
            <div className="globe-fallback-wrap">
              <PhotoGlobe />
            </div>
          ) : (
            <div className="globe-tilt">
              <Globe
                target={null}
                markers={[]}
                size={size}
                onTextureFail={() => setTexFailed(true)}
              />
            </div>
          )}
        </div>

        <div className="globe-info">
          <h3 className="globe-title">WanderHue</h3>
          <p className="globe-sub">
            A travel journal of every country on Earth — the places worth standing in, the dishes worth tasting.
          </p>
          {!texFailed ? <p className="globe-hint">Drag the earth to spin it</p> : null}
          <div className="globe-actions">
            <button type="button" className="globe-cta" onClick={onClose}>
              Start exploring
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
