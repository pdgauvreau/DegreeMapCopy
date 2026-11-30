/**
 * Full-screen maroon curtain for the dashboard ↔ plan-editor transition.
 *   phase="cover"  → sweeps in to fill the screen, then holds (a spinner
 *                    fades in once fully covered) until the destination
 *                    page reports it's ready to be revealed
 *   phase="reveal" → keeps sweeping through and off-screen, uncovering the new page
 *   phase="idle"   → not rendered
 *
 * direction="forward" (dashboard → plan) sweeps up from the bottom, then off
 * the top. direction="reverse" (plan → dashboard) mirrors it: sweeps down
 * from the top, then off the bottom.
 *
 * Each direction's two keyframes share their boundary value (translateY(0)),
 * so the swap from cover to reveal is seamless even if a frame is dropped
 * between them.
 */
export default function PageWipe({ phase, direction = 'forward' }) {
  if (phase !== 'cover' && phase !== 'reveal') return null
  const suffix = direction === 'reverse' ? `${phase}-reverse` : phase
  return (
    <div aria-hidden="true" className={`page-wipe page-wipe--${suffix}`}>
      {phase === 'cover' && <span className="page-wipe__spinner" />}
    </div>
  )
}
