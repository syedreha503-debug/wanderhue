// Img — an image that never shows a broken-image icon.
// Give it a list of URLs (best first). On error it tries the next one;
// if every source fails it removes itself from the page entirely.
import { useState } from 'react'

export default function Img({ srcs, alt = '', className, eager = false, ...rest }) {
  const list = (Array.isArray(srcs) ? srcs : [srcs]).filter(Boolean)
  const [index, setIndex] = useState(0)

  if (list.length === 0 || index >= list.length) return null

  return (
    <img
      src={list[index]}
      alt={alt}
      className={className}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
      onError={() => setIndex((i) => i + 1)}
      {...rest}
    />
  )
}
