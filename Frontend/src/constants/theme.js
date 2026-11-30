export const mono = { fontFamily: "'Space Mono', monospace" }

/* ── Progress colours ──────────────────────────────────────────────
   Saturated so progress reads at a glance against the cream page.
   Completed is a deep green and planned a mid blue -- close in
   lightness but clearly different in hue, and bars also split them
   with a light seam.
   Red stays reserved for problems (prerequisite warnings).
   `onDark` variants are for bars drawn on the maroon selected row.   */
export const progress = {
  completed:       '#15803d',
  completedFill:   'linear-gradient(90deg, #15803d, #22a35a)',
  // Solid, so the planned segment's tip doesn't fade into the track
  // (3.5:1 against the cream card)
  planned:         '#2f7fd6',
  plannedFill:     '#2f7fd6',
  // Dark enough that the bar's full length reads, not just its fill
  track:           '#cbbcad',
  trackEdge:       'inset 0 0 0 1px rgba(74,34,22,0.10)',
  completedOnDark: '#86efac',
  plannedOnDark:   '#bfe0ff',
  trackOnDark:     'rgba(255,255,255,0.22)',
}

// Shared easing for the tactile button states below
export const press3dTransition =
  'transform 0.09s ease, box-shadow 0.13s ease, background-color 0.13s ease, color 0.13s ease'

/* ── Raised maroon CTA ──────────────────────────────────────────────
   Static: top highlight + a solid dark "lip" underneath + soft cast
   shadow, so it reads as a physical slab.
   Hover:  lifts 1px, shadow deepens.
   Pressed: drops 2px, shadow collapses to an inset — pushed in.        */
export function primaryButton3D({ hovered = false, pressed = false } = {}) {
  return {
    ...mono,
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    color: '#f1eeeb',
    backgroundColor: pressed ? '#6b1717' : hovered ? '#8f2222' : '#7f1d1d',
    transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-1px)' : 'translateY(0)',
    boxShadow: pressed
      ? 'inset 0 2px 6px rgba(0,0,0,0.45), 0 1px 2px rgba(90,20,20,0.30)'
      : hovered
        ? 'inset 0 1px 0 rgba(255,255,255,0.30), inset 0 -3px 0 rgba(0,0,0,0.32), 0 9px 20px rgba(90,20,20,0.36)'
        : 'inset 0 1px 0 rgba(255,255,255,0.24), inset 0 -3px 0 rgba(0,0,0,0.28), 0 4px 10px rgba(90,20,20,0.26)',
    transition: press3dTransition,
  }
}

/* ── Raised paper pill — secondary actions ─────────────────────────
   `onDark` swaps to a translucent light key for use on the maroon
   card-hover fill. `tone: 'danger'` shifts the active colour to red.  */
export function pillButton3D({ hovered = false, pressed = false, onDark = false, tone = 'neutral' } = {}) {
  if (onDark) {
    return {
      ...mono,
      padding: '6px 14px',
      fontSize: '11px',
      textTransform: 'uppercase',
      letterSpacing: '0.12em',
      borderRadius: '4px',
      border: '1px solid rgba(242,235,227,0.28)',
      cursor: 'pointer',
      color: hovered || pressed ? '#f6f1ea' : 'rgba(242,235,227,0.6)',
      backgroundColor: pressed ? 'rgba(0,0,0,0.20)' : hovered ? 'rgba(255,255,255,0.15)' : 'rgba(255,255,255,0.07)',
      transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-1px)' : 'translateY(0)',
      boxShadow: pressed
        ? 'inset 0 2px 5px rgba(0,0,0,0.35)'
        : hovered
          ? '0 3px 0 rgba(0,0,0,0.28), 0 6px 12px rgba(0,0,0,0.22)'
          : '0 2px 0 rgba(0,0,0,0.24), 0 3px 6px rgba(0,0,0,0.16)',
      transition: press3dTransition,
    }
  }

  const restColor   = tone === 'danger' ? '#a58c82' : '#756859'
  const activeColor  = tone === 'danger' ? '#7f1d1d' : '#4a2216'
  return {
    ...mono,
    padding: '6px 14px',
    fontSize: '11px',
    textTransform: 'uppercase',
    letterSpacing: '0.12em',
    borderRadius: '4px',
    border: '1px solid #e2dace',
    cursor: 'pointer',
    color: hovered || pressed ? activeColor : restColor,
    backgroundColor: pressed ? '#ece3d8' : hovered ? '#f6f2ed' : '#f1eeeb',
    transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-1px)' : 'translateY(0)',
    boxShadow: pressed
      ? 'inset 0 2px 4px rgba(90,43,29,0.22)'
      : hovered
        ? '0 3px 0 #d9cfc4, 0 6px 12px rgba(90,43,29,0.16)'
        : '0 2px 0 #d9cfc4, 0 3px 6px rgba(90,43,29,0.10)',
    transition: press3dTransition,
  }
}

/* ── Raised dashed surface — the "New Plan" affordance ─────────────── */
export function surface3D({ hovered = false, pressed = false } = {}) {
  return {
    borderRadius: '3px',
    cursor: 'pointer',
    border: `1px dashed ${hovered || pressed ? '#7f1d1d' : '#998b7e'}`,
    backgroundColor: pressed ? 'rgba(127,29,29,0.09)' : hovered ? 'rgba(127,29,29,0.045)' : '#f4f0ec',
    transform: pressed ? 'translateY(2px)' : hovered ? 'translateY(-2px)' : 'translateY(0)',
    boxShadow: pressed
      ? 'inset 0 2px 6px rgba(90,43,29,0.18)'
      : hovered
        ? '0 6px 0 #ddd3c8, 0 10px 20px rgba(90,43,29,0.16)'
        : '0 4px 0 #e0d7cc, 0 5px 10px rgba(90,43,29,0.10)',
    transition: press3dTransition,
  }
}
