import { mono } from '../constants/theme'

/* The plan editor header's health check, and the button that opens the Plan
   check panel: "Plan check · N" (N = the panel's rows), red if anything
   blocks the plan (unmet prerequisites, a full-time semester short of
   credits) and amber for warnings, or "✓ On Track". Hovering sums it up.

   issues: { prereqs, terms, loads, groups }, the same lists the panel shows. */
export default function ReadinessLabel({ issues, creditsShort, totalRequired, onClick, expanded = false }) {
  const { prereqs, terms, loads, groups } = issues
  const count = prereqs.length + terms.length + loads.length + groups.length
  const blocking = prereqs.length > 0 || loads.some(l => l.kind === 'short')
  const tone = blocking ? 'alert' : count > 0 || creditsShort > 0 ? 'caution' : 'ok'
  const text = tone === 'ok' ? '✓ On Track' : count > 0 ? `Plan check · ${count}` : 'Plan check'

  const colors = {
    alert:   { color: '#b91c1c', background: 'rgba(220,38,38,0.08)', border: 'rgba(220,38,38,0.35)' },
    caution: { color: '#92400e', background: 'rgba(201,138,18,0.10)', border: 'rgba(201,138,18,0.45)' },
    ok:      { color: '#15803d', background: 'rgba(21,128,61,0.08)', border: 'rgba(21,128,61,0.35)' },
  }[tone]
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
  const summary = [
    prereqs.length > 0 && plural(prereqs.length, 'prerequisite conflict'),
    terms.length > 0 && plural(terms.length, 'term warning'),
    loads.length > 0 && plural(loads.length, 'credit load warning'),
    groups.length > 0 && `${plural(groups.length, 'requirement group')} not yet covered`,
    creditsShort > 0 && `${creditsShort} more credits to reach ${totalRequired}`,
  ].filter(Boolean).join(' · ') || 'Nothing to fix'

  return (
    <button
      type="button"
      data-tour="plan-check"
      onClick={onClick}
      aria-expanded={expanded}
      aria-haspopup="dialog"
      title={`${summary}. Click for the full list.`}
      className="text-xs uppercase whitespace-nowrap"
      style={{
        ...mono, fontSize: '10px', letterSpacing: '0.12em', fontWeight: 700,
        color: colors.color, backgroundColor: colors.background, border: `1px solid ${colors.border}`,
        borderRadius: '3px', padding: '3px 8px', cursor: 'pointer',
        display: 'inline-flex', alignItems: 'center', gap: '6px',
      }}
    >
      {text}
      <svg width="8" height="8" viewBox="0 0 12 12" fill="none" aria-hidden="true"
        style={{ transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.15s' }}>
        <path d="M2.5 4.5 6 8l3.5-3.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </button>
  )
}
