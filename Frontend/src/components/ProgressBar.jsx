import { progress } from '../constants/theme'

// Two-color progress bar: a completed segment and a planned segment,
// stacked left-to-right over a track representing the total.
export default function ProgressBar({
  completed = 0,
  planned = 0,
  total = 1,
  height = '4px',
  trackColor = progress.track,
  trackOpacity = 1,
  completedColor = progress.completedFill,
  plannedColor = progress.plannedFill,
  seamColor = 'rgba(255,255,255,0.9)',
}) {
  const safeTotal = total > 0 ? total : 1
  const completedPct = Math.min(100, (completed / safeTotal) * 100)
  const plannedPct = Math.min(100 - completedPct, (planned / safeTotal) * 100)

  return (
    <div style={{
      position: 'relative', height, borderRadius: '99px',
      backgroundColor: trackColor, opacity: trackOpacity, overflow: 'hidden',
      boxShadow: progress.trackEdge,
    }}>
      <div style={{
        position: 'absolute', left: 0, top: 0, height: '100%',
        width: `${completedPct}%`, background: completedColor,
        boxShadow: 'inset 0 1px 0 rgba(255,255,255,0.28)',
        transition: 'width 1.8s cubic-bezier(0.22, 1, 0.36, 1)',
      }} />
      <div style={{
        position: 'absolute', left: `${completedPct}%`, top: 0, height: '100%',
        width: `${plannedPct}%`, background: plannedColor,
        // A light seam where planned meets completed, so the two stay
        // distinct even where their hues are hard to tell apart
        boxShadow: `inset 0 1px 0 rgba(255,255,255,0.28)${completedPct > 0 ? `, inset 1.5px 0 0 ${seamColor}` : ''}`,
        transition: 'left 1.8s cubic-bezier(0.22, 1, 0.36, 1), width 1.8s cubic-bezier(0.22, 1, 0.36, 1)',
      }} />
    </div>
  )
}
