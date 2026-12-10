// Globe — a lightweight, hand-illustrated rotating earth on a plain
// canvas. No 3D library, no new dependency.
//
// The look is a vintage atlas plate, not a stock CGI render: the NASA
// Blue Marble photo is repainted once, at load, into flat dusty-teal
// ocean, parchment land, sage vegetation, ivory ice, inked coastlines
// and paper grain — the journal's own colours. If the repaint ever
// fails (e.g. the pixels cannot be read), the raw photo is used
// instead; if the texture itself fails to load, onTextureFail fires
// and the parent shows the country's photo — never an error.
//
// It stays light on purpose, because the old renderer lagged on
// phones: a lat/lon grid of small quads (~310 draws a frame), a
// small 360x180 painted texture, the animation capped at 30 fps,
// and render-on-demand — once a country globe has arrived on its
// country and nobody is dragging, the loop stops entirely and the
// canvas simply holds its last frame. The welcome globe keeps only
// a very slow drift. Nothing spins until the texture is painted and
// the popup has had a moment to open.
//
// Centring: the globe eases BOTH its longitude (rot) and its
// latitude (tilt) toward the target country, so the country sits
// dead-centre on the disc. The projection is a tilted orthographic
// one, so the texture slices and the markers use the same tilt.
import { useEffect, useRef, useState } from 'react'

const TEX_URL =
  // Direct upload.wikimedia.org URL — NOT the Special:FilePath URL.
  // The FilePath URL 302/301-redirects cross-origin, and Chromium
  // rejects a crossOrigin='anonymous' image load whose redirect
  // chain crosses origins (MissingAllowOriginHeader), so the globe
  // never rendered live: the texture errored and every globe fell
  // back to a still photo. The direct URL loads with CORS and its
  // pixels are readable (verified in a real browser). Keep the
  // try/catch + onTextureFail fallback: if this ever fails, the
  // popup still shows the country's photo, never an error.
  'https://upload.wikimedia.org/wikipedia/commons/a/ac/Earthmap1000x500.jpg'
// Working size of the painted texture. Small on purpose: flat atlas
// colours stay soft when scaled up, and sampling stays cheap.
const TEX_W = 360
const TEX_H = 180
const SPIN_SPEED = 0.05 // radians per second — a slow, gentle drift
const FRAME_MS = 1000 / 30 // cap the animation at 30 frames per second
const SETTLE_MS = 450 // wait this long after the texture is ready before any motion
const REDUCED = () =>
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

const rad = (deg) => (deg * Math.PI) / 180
const deg = (r) => (r * 180) / Math.PI
// Shortest signed turn from `from` to `to`, in degrees (-180..180).
const deltaDeg = (from, to) => ((to - from + 540) % 360) - 180
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))

// Repaint the photorealistic photo into a flat atlas illustration.
// Ocean: dusty teal wash. Land: parchment sand, sage green, olive,
// ivory ice. Coastlines get a soft ink edge, and every pixel gets a
// little paper grain. Throws if the pixels cannot be read (a tainted
// canvas) — the caller then falls back to the raw photo.
function paintTexture(img) {
  const cv = document.createElement('canvas')
  cv.width = TEX_W
  cv.height = TEX_H
  const c = cv.getContext('2d', { willReadFrequently: true })
  c.drawImage(img, 0, 0, TEX_W, TEX_H)
  const d = c.getImageData(0, 0, TEX_W, TEX_H)
  const px = d.data
  const land = new Uint8Array(TEX_W * TEX_H)
  for (let i = 0; i < TEX_W * TEX_H; i++) {
    const r = px[i * 4]
    const g = px[i * 4 + 1]
    const b = px[i * 4 + 2]
    land[i] = b > r + 12 && b >= g ? 0 : 1
  }
  // Deterministic grain, so the paper looks the same every load.
  const grain = (x, y) => {
    let v = (x * 374761393 + y * 668265263) >>> 0
    v = Math.imul(v ^ (v >>> 13), 1274126177) >>> 0
    return (((v ^ (v >>> 16)) & 0xff) / 255 - 0.5) * 14
  }
  for (let y = 0; y < TEX_H; y++) {
    for (let x = 0; x < TEX_W; x++) {
      const i = y * TEX_W + x
      const r = px[i * 4]
      const g = px[i * 4 + 1]
      const b = px[i * 4 + 2]
      const lum = (r + g + b) / 765
      const j = grain(x, y)
      let cr
      let cg
      let cb
      if (!land[i]) {
        const t = 0.55 + 0.45 * lum
        cr = 96 + 44 * t + j
        cg = 138 + 44 * t + j
        cb = 130 + 40 * t + j
      } else {
        const mx = Math.max(r, g, b)
        if (mx > 205 && Math.abs(r - g) < 18 && Math.abs(g - b) < 18) {
          cr = 238 + j
          cg = 232 + j
          cb = 214 + j
        } else if (g >= r && g >= b) {
          const t = 0.45 + 0.55 * lum
          cr = 104 + 52 * t + j
          cg = 122 + 52 * t + j
          cb = 76 + 42 * t + j
        } else if (r > g && g > b) {
          const t = 0.45 + 0.55 * lum
          cr = 186 + 44 * t + j
          cg = 158 + 40 * t + j
          cb = 106 + 36 * t + j
        } else {
          const t = 0.45 + 0.55 * lum
          cr = 116 + 40 * t + j
          cg = 112 + 40 * t + j
          cb = 78 + 34 * t + j
        }
        let coast = false
        if (x > 0 && !land[i - 1]) coast = true
        else if (x < TEX_W - 1 && !land[i + 1]) coast = true
        else if (y > 0 && !land[i - TEX_W]) coast = true
        else if (y < TEX_H - 1 && !land[i + TEX_W]) coast = true
        if (coast) {
          cr = cr * 0.42 + 99 * 0.58
          cg = cg * 0.42 + 80 * 0.58
          cb = cb * 0.42 + 56 * 0.58
        }
      }
      px[i * 4] = cr < 0 ? 0 : cr > 255 ? 255 : cr
      px[i * 4 + 1] = cg < 0 ? 0 : cg > 255 ? 255 : cg
      px[i * 4 + 2] = cb < 0 ? 0 : cb > 255 ? 255 : cb
    }
  }
  c.putImageData(d, 0, 0)
  return cv
}

export default function Globe({ target, markers = [], size = 340, onTextureFail }) {
  const canvasRef = useRef(null)
  const [texReady, setTexReady] = useState(false)
  const failRef = useRef(onTextureFail)
  failRef.current = onTextureFail

  // Markers live in a ref too, so a new markers array from the parent
  // never restarts the animation loop.
  const markersRef = useRef(markers)
  markersRef.current = markers
  const anim = useRef({
    rot: rad(-20), // start over the Atlantic — a pretty first view
    tilt: 0, // latitude at the disc centre; eased to the target's lat
    targetRot: null,
    targetTilt: null,
    arrived: false,
    dragging: false,
    lastX: 0,
    lastY: 0,
    idleUntil: 0,
    tex: null,
    failed: false,
    startAt: 0, // no motion before this time (texture + popup settle)
    kick: null, // set by the render loop; restarts it after a stop
  })

  // Load the earth texture once, then repaint it as an atlas plate.
  useEffect(() => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    let done = false
    const failTimer = setTimeout(() => {
      if (!done) {
        done = true
        anim.current.failed = true
        if (failRef.current) failRef.current()
      }
    }, 10000)
    img.onload = () => {
      if (done) return
      done = true
      clearTimeout(failTimer)
      let tex = img
      try {
        tex = paintTexture(img)
      } catch (e) {
        // Pixels unreadable (e.g. a tainted canvas): the raw photo
        // still works as a texture, just without the painted look.
        tex = img
      }
      anim.current.tex = tex
      anim.current.startAt = performance.now() + SETTLE_MS
      setTexReady(true)
      if (anim.current.kick) anim.current.kick()
    }
    img.onerror = () => {
      if (done) return
      done = true
      clearTimeout(failTimer)
      anim.current.failed = true
      if (failRef.current) failRef.current()
    }
    img.src = TEX_URL
    return () => {
      done = true
      clearTimeout(failTimer)
    }
  }, [])

  // Ease towards a new target country (shortest way round). Both the
  // longitude AND the latitude ease, so the country ends up
  // dead-centre on the disc.
  const targetKey = target ? `${target.lat},${target.lng}` : ''
  useEffect(() => {
    if (!target) {
      anim.current.targetRot = null
      anim.current.targetTilt = null
      anim.current.arrived = false
      return
    }
    anim.current.targetRot = rad(target.lng)
    anim.current.targetTilt = rad(target.lat)
    anim.current.arrived = false
    anim.current.idleUntil = 0
    if (REDUCED()) {
      // No animation for reduced motion: snap straight to the country.
      anim.current.rot = anim.current.targetRot
      anim.current.tilt = anim.current.targetTilt
      anim.current.arrived = true
    }
    if (anim.current.kick) anim.current.kick()
  }, [target, targetKey]) // eslint-disable-line react-hooks/exhaustive-deps

  // The render loop: capped at 30 fps, and it STOPS when there is
  // nothing left to animate (a country globe that has arrived and
  // nobody is dragging). The canvas simply holds its last frame
  // until a drag, a new target, or the tab coming back wakes it.
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    const S = size
    canvas.width = S * dpr
    canvas.height = S * dpr
    const cx = (S * dpr) / 2
    const cy = (S * dpr) / 2
    const R = (S * dpr) / 2 - 4 * dpr
    const reduced = REDUCED()
    const a = anim.current
    let raf = 0
    let last = performance.now()
    let lastDraw = 0
    let visible = true

    const keepGoing = () =>
      a.dragging || (a.targetRot !== null && !a.arrived) || a.targetRot === null
    const kick = () => {
      if (!raf && visible) {
        last = performance.now()
        raf = requestAnimationFrame(loop)
      }
    }
    a.kick = kick

    // Tilted orthographic projection: (lat, lng) -> screen point.
    // tilt is the latitude sitting at the disc centre.
    const project = (lat, lng, rotDeg, tilt) => {
      const dLon = rad(deltaDeg(rotDeg, lng))
      const la = rad(lat)
      const cosTilt = Math.cos(tilt)
      const sinTilt = Math.sin(tilt)
      const x3 = Math.cos(la) * Math.sin(dLon)
      const y3 = Math.sin(la) * cosTilt - Math.cos(la) * Math.cos(dLon) * sinTilt
      const z = Math.sin(la) * sinTilt + Math.cos(la) * Math.cos(dLon) * cosTilt
      return { px: cx + x3 * R, py: cy - y3 * R, z }
    }

    const draw = (now) => {
      if (typeof window !== 'undefined' && window.__WANDERHUE_DEBUG) {
        window.__globeDraws = (window.__globeDraws || 0) + 1
      }
      const rotDeg = deg(a.rot)
      const tilt = a.tilt

      ctx.clearRect(0, 0, canvas.width, canvas.height)
      if (a.tex) {
        // Atmosphere glow behind the sphere.
        const glow = ctx.createRadialGradient(cx, cy, R * 0.55, cx, cy, R * 1.28)
        glow.addColorStop(0, 'rgba(46, 140, 130, 0)')
        glow.addColorStop(0.78, 'rgba(46, 140, 130, 0.10)')
        glow.addColorStop(1, 'rgba(46, 140, 130, 0)')
        ctx.fillStyle = glow
        ctx.fillRect(0, 0, canvas.width, canvas.height)

        // The sphere: a lat/lon grid of small quads, each drawn as
        // TWO triangles. An affine map is fixed by 3 points, so a
        // triangle's texture lands exactly on its screen triangle —
        // but a quad drawn as one parallelogram only fits 3 of its
        // 4 projected corners: the implied 4th corner is off by up
        // to ~30 px (measured), so every 10° band sat sideways
        // against its neighbours — the stepped rectangular slabs
        // (Sahara as a shifted rectangle, Eurasia as a flat tan
        // slab). Two triangles per quad share every edge exactly
        // with their neighbours, so the mesh is watertight: no
        // seams, no offset slabs, at any tilt. Costs ~650 small
        // draws a frame, still fewer than the 480 slices it
        // replaces in spirit, and each triangle is clipped to
        // itself so its texture cannot spill into the other half.
        const tex = a.tex
        const texW = tex.naturalWidth || tex.width
        const texH = tex.naturalHeight || tex.height
        const DLON = 10
        const DLAT = 10
        // Draw one texture triangle onto one screen triangle.
        // Grown a hair (4%) about its centroid so neighbours
        // overlap instead of leaving hairline cracks, and clipped
        // to itself so the texture cannot spill past its edges.
        const drawTri = (sx0, sy0, sx1, sy1, sx2, sy2, P0, P1, P2) => {
          const area = (P1.px - P0.px) * (P2.py - P0.py) - (P1.py - P0.py) * (P2.px - P0.px)
          if (Math.abs(area) < 0.01) return // degenerate (pole-row half)
          const gx = (P0.px + P1.px + P2.px) / 3
          const gy = (P0.py + P1.py + P2.py) / 3
          const k = 1.04
          const q0x = gx + (P0.px - gx) * k
          const q0y = gy + (P0.py - gy) * k
          const q1x = gx + (P1.px - gx) * k
          const q1y = gy + (P1.py - gy) * k
          const q2x = gx + (P2.px - gx) * k
          const q2y = gy + (P2.py - gy) * k
          const ux = sx1 - sx0
          const uy = sy1 - sy0
          const vx = sx2 - sx0
          const vy = sy2 - sy0
          const det = ux * vy - uy * vx
          if (Math.abs(det) < 1e-6) return
          const wx = q1x - q0x
          const wy = q1y - q0y
          const zx = q2x - q0x
          const zy = q2y - q0y
          const ma = (wx * vy - zx * uy) / det
          const mb = (wy * vy - zy * uy) / det
          const mc = (zx * ux - wx * vx) / det
          const md = (zy * ux - wy * vx) / det
          const me = q0x - ma * sx0 - mc * sy0
          const mf = q0y - mb * sx0 - md * sy0
          ctx.save()
          ctx.beginPath()
          ctx.moveTo(q0x, q0y)
          ctx.lineTo(q1x, q1y)
          ctx.lineTo(q2x, q2y)
          ctx.closePath()
          ctx.clip()
          ctx.setTransform(ma, mb, mc, md, me, mf)
          ctx.drawImage(tex, 0, 0)
          ctx.restore()
        }
        // Clip the quads to a true circle: without this, the limb
        // cells' corners poke past the disc and the globe's edge
        // looks serrated, like a gear. The clip costs one path per
        // frame; the shading, limb and markers are drawn after the
        // restore, unclipped.
        ctx.save()
        ctx.beginPath()
        ctx.arc(cx, cy, R, 0, Math.PI * 2)
        ctx.clip()
        for (let lat0 = -90; lat0 < 90; lat0 += DLAT) {
          const lat1 = lat0 + DLAT
          const sy = ((90 - lat1) / 180) * texH
          const sh = (DLAT / 180) * texH
          const poleRow = lat0 === -90 || lat1 === 90
          for (let lon0 = -180; lon0 < 180; lon0 += DLON) {
            const lon1 = lon0 + DLON
            const p00 = project(lat0, lon0, rotDeg, tilt)
            const p10 = project(lat0, lon1, rotDeg, tilt)
            const p01 = project(lat1, lon0, rotDeg, tilt)
            const p11 = project(lat1, lon1, rotDeg, tilt)
            // Skip cells facing away. A pole-row cell's centre can
            // sit behind the limb while its pole vertex is still
            // visible, so pole rows use any-corner-visible instead
            // of the centre test (the centre test left a dark fan
            // of missing wedges around the pole at the limb).
            if (poleRow) {
              if (Math.max(p00.z, p10.z, p01.z, p11.z) < 0.02) continue
            } else {
              const cc = project((lat0 + lat1) / 2, (lon0 + lon1) / 2, rotDeg, tilt)
              if (cc.z < 0.02) continue
            }
            const sx = ((lon0 + 180) / 360) * texW
            const sw = (DLON / 360) * texW
            // Texture corners: a=(lon0,lat0) bottom-left, b=(lon1,lat0),
            // c=(lon1,lat1), d=(lon0,lat1). Screen corners match.
            drawTri(sx, sy + sh, sx + sw, sy + sh, sx + sw, sy, p00, p10, p11)
            drawTri(sx, sy + sh, sx + sw, sy, sx, sy, p00, p11, p01)
          }
        }
        ctx.restore()

        // Soft spherical shading + a thin gold limb. Lighter than
        // before, so the painted atlas colours stay readable.
        const shade = ctx.createRadialGradient(
          cx - R * 0.4, cy - R * 0.45, R * 0.15, cx, cy, R,
        )
        shade.addColorStop(0, 'rgba(255,255,255,0.10)')
        shade.addColorStop(0.55, 'rgba(6,12,28,0)')
        shade.addColorStop(1, 'rgba(6,12,28,0.30)')
        ctx.fillStyle = shade
        ctx.beginPath()
        ctx.arc(cx, cy, R, 0, Math.PI * 2)
        ctx.fill()
        ctx.strokeStyle = 'rgba(176, 141, 79, 0.55)'
        ctx.lineWidth = 1.2 * dpr
        ctx.beginPath()
        ctx.arc(cx, cy, R - 0.6 * dpr, 0, Math.PI * 2)
        ctx.stroke()

        // Markers — gold dots on the facing hemisphere, fading at
        // the limb. The country (teal) pin is drawn LAST, on top,
        // bigger and ringed, so it never hides under the gold cluster.
        const t = now / 1000
        const marks = markersRef.current
        let main = null
        for (const mk of marks) {
          if (mk.main) {
            const p = project(mk.lat, mk.lng, rotDeg, tilt)
            main = { ...p, label: mk.label }
          }
        }
        const mainClear = 13 * dpr // keep gold pins this far from the teal pin
        for (let m = 0; m < marks.length; m++) {
          const mk = marks[m]
          if (mk.main) continue
          const { px, py, z } = project(mk.lat, mk.lng, rotDeg, tilt)
          if (z <= 0.03) continue
          let x = px
          let y = py
          if (main && main.z > 0.03) {
            const ddx = x - main.px
            const ddy = y - main.py
            const dist = Math.sqrt(ddx * ddx + ddy * ddy)
            if (dist < mainClear) {
              // A gold pin landing on the country pin gets nudged
              // out to the halo's edge, so the two never merge.
              const ang = dist > 0.01 ? Math.atan2(ddy, ddx) : m * 2.39996
              x = main.px + Math.cos(ang) * mainClear
              y = main.py + Math.sin(ang) * mainClear
            }
          }
          const alpha = Math.min(1, z * 1.8)
          const pulse = 5 * dpr + 2.2 * dpr * Math.sin(t * 2.2 + m * 1.7)
          ctx.globalAlpha = alpha * 0.5
          ctx.strokeStyle = '#e8c87a'
          ctx.lineWidth = 1.4 * dpr
          ctx.beginPath()
          ctx.arc(x, y, pulse, 0, Math.PI * 2)
          ctx.stroke()
          ctx.globalAlpha = alpha
          ctx.fillStyle = '#d9a441'
          ctx.beginPath()
          ctx.arc(x, y, 3.4 * dpr, 0, Math.PI * 2)
          ctx.fill()
          ctx.strokeStyle = '#fffdf6'
          ctx.lineWidth = 1.2 * dpr
          ctx.beginPath()
          ctx.arc(x, y, 3.4 * dpr, 0, Math.PI * 2)
          ctx.stroke()
          ctx.globalAlpha = 1
        }
        if (main && main.z > 0.03) {
          const alpha = Math.min(1, main.z * 1.8)
          const pulse = 9.5 * dpr + 2.5 * dpr * Math.sin(t * 2.2)
          ctx.globalAlpha = alpha * 0.55
          ctx.strokeStyle = '#0e5f59'
          ctx.lineWidth = 1.6 * dpr
          ctx.beginPath()
          ctx.arc(main.px, main.py, pulse, 0, Math.PI * 2)
          ctx.stroke()
          // White halo + gold ring around a larger teal dot: the
          // country pin always reads as separate from the gold pins.
          ctx.globalAlpha = alpha
          ctx.fillStyle = '#fffdf6'
          ctx.beginPath()
          ctx.arc(main.px, main.py, 7.8 * dpr, 0, Math.PI * 2)
          ctx.fill()
          ctx.fillStyle = '#0e5f59'
          ctx.beginPath()
          ctx.arc(main.px, main.py, 6 * dpr, 0, Math.PI * 2)
          ctx.fill()
          ctx.strokeStyle = '#e8c87a'
          ctx.lineWidth = 1.2 * dpr
          ctx.beginPath()
          ctx.arc(main.px, main.py, 7.8 * dpr, 0, Math.PI * 2)
          ctx.stroke()
          ctx.globalAlpha = 1
        }
      }
    }

    const loop = (now) => {
      raf = 0
      if (!visible) return
      // 30 fps cap: skip the draw, try again next frame.
      if (now - lastDraw < FRAME_MS) {
        raf = requestAnimationFrame(loop)
        return
      }
      lastDraw = now
      const dt = Math.min((now - last) / 1000, 0.05)
      last = now
      // No motion at all until the texture is painted and the popup
      // has had a moment to open — the globe never spins into view.
      if (!reduced && a.tex && now >= a.startAt) {
        if (a.dragging) {
          // held by the finger — no auto motion
        } else if (a.targetRot !== null && !a.arrived && now > a.idleUntil) {
          const d = deltaDeg(deg(a.rot), deg(a.targetRot))
          const k = Math.min(1, dt * 2.4)
          a.rot += rad(d) * k
          const dTilt = (a.targetTilt ?? 0) - a.tilt
          a.tilt += dTilt * k
          if (Math.abs(d) < 0.4 && Math.abs(deg(dTilt)) < 0.4) {
            a.rot = a.targetRot
            a.tilt = a.targetTilt
            a.arrived = true
          }
        } else if (a.targetRot === null && now > a.idleUntil) {
          // No country to show (the welcome globe): a slow, gentle
          // drift, and the tilt eases back to level if it was dragged.
          // With a country target, HOLD on it once arrived — the old
          // code spun away again after arriving, so the country
          // drifted off-centre and its pins slid out of view.
          a.rot += SPIN_SPEED * dt
          a.tilt += (0 - a.tilt) * Math.min(1, dt * 2.4)
        }
      }
      draw(now)
      // Stop the loop when nothing is moving: the canvas holds its
      // last frame for free until a drag, a new target, or the tab
      // coming back wakes it with kick().
      if (keepGoing()) raf = requestAnimationFrame(loop)
    }

    const onVis = () => {
      visible = !document.hidden
      last = performance.now()
      if (visible) kick()
    }
    document.addEventListener('visibilitychange', onVis)

    // Drag to spin: horizontal drag turns the earth, vertical drag
    // tilts it; after 2.5 s idle it glides back to the country (or
    // resumes its slow drift for the welcome globe).
    const el = canvas
    const down = (e) => {
      a.dragging = true
      a.lastX = e.clientX
      a.lastY = e.clientY
      el.setPointerCapture(e.pointerId)
      kick()
    }
    const move = (e) => {
      if (!a.dragging) return
      const dx = e.clientX - a.lastX
      const dy = e.clientY - a.lastY
      a.lastX = e.clientX
      a.lastY = e.clientY
      a.rot += dx * 0.005
      a.tilt = clamp(a.tilt - dy * 0.005, -1.45, 1.45)
      a.arrived = false
    }
    const up = () => {
      if (!a.dragging) return
      a.dragging = false
      a.idleUntil = performance.now() + 2500
    }
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)
    kick()
    return () => {
      if (raf) cancelAnimationFrame(raf)
      a.kick = null
      document.removeEventListener('visibilitychange', onVis)
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', up)
    }
  }, [size])

  return (
    <div className="globe-stage-inner">
      <canvas
        ref={canvasRef}
        className="globe-canvas"
        style={{ width: size, height: size }}
        role="img"
        aria-label="A rotating three-dimensional earth"
      />
      {!texReady ? <div className="globe-loading" aria-hidden="true" /> : null}
    </div>
  )
}
