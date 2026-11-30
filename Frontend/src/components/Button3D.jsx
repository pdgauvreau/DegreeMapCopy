import { useState } from 'react'
import { primaryButton3D, pillButton3D } from '../constants/theme'

/**
 * Tactile button with distinct static / hover / pressed states.
 *   variant="primary" → raised maroon CTA
 *   variant="pill"     → raised paper pill (pass onDark for the maroon fill)
 */
export default function Button3D({
  variant = 'pill',
  tone = 'neutral',
  onDark = false,
  style,
  children,
  onMouseEnter,
  onMouseLeave,
  onMouseDown,
  onMouseUp,
  onBlur,
  ...rest
}) {
  const [hovered, setHovered] = useState(false)
  const [pressed, setPressed] = useState(false)

  const base = variant === 'primary'
    ? primaryButton3D({ hovered, pressed })
    : pillButton3D({ hovered, pressed, onDark, tone })

  return (
    <button
      {...rest}
      onMouseEnter={e => { setHovered(true); onMouseEnter?.(e) }}
      onMouseLeave={e => { setHovered(false); setPressed(false); onMouseLeave?.(e) }}
      onMouseDown={e => { setPressed(true); onMouseDown?.(e) }}
      onMouseUp={e => { setPressed(false); onMouseUp?.(e) }}
      onBlur={e => { setPressed(false); onBlur?.(e) }}
      style={{ ...base, ...style }}
    >
      {children}
    </button>
  )
}
