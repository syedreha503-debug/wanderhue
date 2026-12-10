// MenuBar — the site's menu, so it is easy to guide and navigate.
// Desktop: a slim row under the masthead (Home, The List, Saved
// Journeys, Search), in the journal's own small-caps style.
// Phone: the same four, thumb-friendly, as a fixed bottom bar with
// icons — the masthead row hides there so the look stays uncluttered.
function HomeIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M4 11 L 12 4 L 20 11" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M6 10 V 20 H 18 V 10" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function ListIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M8 6 H 20 M 8 12 H 20 M 8 18 H 20" strokeLinecap="round" />
      <circle cx="4.5" cy="6" r="1" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="12" r="1" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="18" r="1" fill="currentColor" stroke="none" />
    </svg>
  )
}

function HeartIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path
        d="M12 21 C 7 16.5, 3 13.2, 3 9.3 C 3 6.4, 5.2 4.5, 7.7 4.5 C 9.4 4.5, 11 5.6, 12 7.1 C 13 5.6, 14.6 4.5, 16.3 4.5 C 18.8 4.5, 21 6.4, 21 9.3 C 21 13.2, 17 16.5, 12 21 Z"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20 L 16.5 16.5" strokeLinecap="round" />
    </svg>
  )
}

export default function MenuBar({ section, savedCount, onHome, onList, onSaved, onSearch }) {
  const items = [
    { key: 'home', label: 'Home', Icon: HomeIcon, onClick: onHome },
    { key: 'list', label: 'The List', Icon: ListIcon, onClick: onList },
    { key: 'saved', label: 'Saved Journeys', Icon: HeartIcon, onClick: onSaved, count: savedCount },
    { key: 'search', label: 'Search', Icon: SearchIcon, onClick: onSearch },
  ]
  return (
    <>
      <nav className="masthead-nav menu-desktop" aria-label="Sections">
        {items.map(({ key, label, onClick, count }) => (
          <button
            key={key}
            type="button"
            className={`nav-link${section === key ? ' active' : ''}`}
            onClick={onClick}
          >
            {label}
            {count > 0 ? <span className="count">{count}</span> : null}
          </button>
        ))}
      </nav>

      <nav className="menu-bottom" aria-label="Sections">
        {items.map(({ key, label, Icon, onClick, count }) => (
          <button
            key={key}
            type="button"
            className={`menu-bottom-item${section === key ? ' active' : ''}`}
            onClick={onClick}
          >
            <span className="menu-bottom-icon">
              <Icon />
              {count > 0 ? <span className="menu-bottom-count">{count}</span> : null}
            </span>
            <span className="menu-bottom-label">{label}</span>
          </button>
        ))}
      </nav>
    </>
  )
}
