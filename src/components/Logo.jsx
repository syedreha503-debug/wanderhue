// Logo — a hand-drawn-style SVG aeroplane flying a dashed flight path,
// above the "WanderHue" wordmark in cursive. Drawn by hand in SVG;
// no emoji, no stock icon.
export function PlanePath({ className }) {
  return (
    <svg
      className={className}
      viewBox="0 0 420 34"
      fill="none"
      aria-hidden="true"
      preserveAspectRatio="xMidYMid meet"
    >
      {/* dashed flight path, slightly wobbly like a hand-drawn line */}
      <path
        d="M4 26 C 60 12, 110 28, 170 18 S 290 8, 344 20"
        stroke="var(--gold)"
        strokeWidth="1.6"
        strokeDasharray="1 7"
        strokeLinecap="round"
      />
      {/* little paper plane at the end of the path */}
      <g transform="translate(344 6) rotate(8)">
        <path
          d="M2 12 L 30 2 L 24 22 L 16 14 Z"
          fill="var(--accent)"
          stroke="var(--accent-deep)"
          strokeWidth="1"
          strokeLinejoin="round"
        />
        <path d="M16 14 L 30 2" stroke="#fff" strokeWidth="0.9" />
      </g>
      {/* tiny hand-drawn stars / sparkles */}
      <path d="M96 8 l 1.6 4 4 1.6 -4 1.6 -1.6 4 -1.6 -4 -4 -1.6 4 -1.6 z" fill="var(--gold)" opacity="0.7" />
      <path d="M300 4 l 1.2 3 3 1.2 -3 1.2 -1.2 3 -1.2 -3 -3 -1.2 3 -1.2 z" fill="var(--gold)" opacity="0.55" />
    </svg>
  )
}

export default function Logo() {
  return (
    <div className="logo-block">
      <PlanePath className="logo-flight" />
      <p className="logo-word">
        Wander<em>Hue</em>
      </p>
      <p className="logo-tag">a slow travel journal &mdash; every country on Earth</p>
    </div>
  )
}
