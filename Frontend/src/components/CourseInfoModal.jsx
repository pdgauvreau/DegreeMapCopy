import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import { getCourse, getCourseInstructors } from '../api/index'
import { offeredTermLabels } from '../lib/termsOffered'
import { usePlan } from '../lib/planContext'
import { getWorkload } from '../api/index'
import { DIFFICULTY_LABELS, workloadSummary } from '../lib/workload'
import WorkloadMeter from './WorkloadMeter'

const TERM_COLORS = {
  Fall:   { bg: '#7f1d1d', text: '#f2ebe3' },
  Spring: { bg: '#1d4f7f', text: '#e3edf2' },
  Summer: { bg: '#7f5a1d', text: '#f2ede3' },
}

// onSetTransfer, when given, adds a "Transfer credit" section: mark the course
// as already met with transfer credit, or undo that (transfer says which)
export default function CourseInfoModal({ course, onClose, transfer = false, onSetTransfer }) {
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  // The course's real prerequisites and offering, from the catalog
  const [details, setDetails] = useState(null)   // null while loading
  const [loadFailed, setLoadFailed] = useState(false)
  useEffect(() => {
    if (!course?.id) return
    let live = true
    getCourse(course.id)
      .then(d => { if (live) setDetails(d) })
      .catch(() => { if (live) setLoadFailed(true) })
    return () => { live = false }
  }, [course?.id])
  const plan = usePlan()

  if (!course) return null

  const offered = course.offeredTerms ?? offeredTermLabels(details?.terms_offered) ?? []
  // Every group is required; any one course in a group satisfies it
  const prereqGroups = details?.prerequisite_groups ?? []
  const satisfies = plan?.satisfiesFor(course.id) ?? course.satisfies ?? []
  const description = course.desc || details?.description
  // Transfer credit: from the caller, or else from the open plan (so the
  // popup on a planned course offers it too)
  const isTransfer = onSetTransfer ? transfer : (plan?.isTransfer?.(course.id) ?? false)
  const setTransfer = onSetTransfer ?? (plan?.setTransfer && course.id ? on => plan.setTransfer(course, on) : null)

  // Portal to <body> so the fixed overlay isn't trapped by a transformed or
  // overflow-clipped ancestor (e.g. a semester column).
  return createPortal(
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0,
        backgroundColor: 'rgba(58, 34, 21, 0.45)',
        zIndex: 1000,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '24px',
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '6px',
          width: '100%',
          maxWidth: '460px',
          // Never taller than the window: the header stays put and the body
          // scrolls, so long courses (and the transfer credit section at the
          // bottom) stay reachable
          maxHeight: '100%',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '0 16px 48px rgba(58,34,21,0.22)',
          overflow: 'hidden',
        }}
      >
        {/* Header */}
        <div style={{ padding: '28px 28px 20px', borderBottom: '1px solid #e0d6cc', flexShrink: 0 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '16px' }}>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px', flexWrap: 'wrap' }}>
                <span className="text-xs font-bold uppercase tracking-[0.1em]"
                  style={{ ...mono, color: '#7f1d1d' }}>
                  {course.code}
                </span>
                <span style={{ width: '1px', height: '12px', backgroundColor: '#998b7e', flexShrink: 0 }} />
                <span className="text-xs font-bold"
                  style={{ ...mono, color: '#756859' }}>
                  {course.credits} credit{course.credits !== 1 ? 's' : ''}
                </span>
              </div>
              <h2 className="font-bold"
                style={{ color: '#3d2215', fontSize: '17px', lineHeight: '1.35', letterSpacing: '-0.01em' }}>
                {course.name}
              </h2>
            </div>
            <button
              onClick={onClose}
              style={{
                flexShrink: 0,
                width: '28px', height: '28px',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: 'none', border: '1px solid #bfb2a5',
                borderRadius: '4px', cursor: 'pointer', color: '#756859',
                transition: 'border-color 0.15s, color 0.15s',
              }}
              onMouseEnter={e => { e.currentTarget.style.borderColor = '#7f1d1d'; e.currentTarget.style.color = '#7f1d1d' }}
              onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5'; e.currentTarget.style.color = '#756859' }}
            >
              <svg width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                <line x1="1" y1="1" x2="9" y2="9" />
                <line x1="9" y1="1" x2="1" y2="9" />
              </svg>
            </button>
          </div>
        </div>

        {/* Body */}
        <div style={{ padding: '22px 28px 28px', display: 'flex', flexDirection: 'column', gap: '20px', overflowY: 'auto', overscrollBehavior: 'contain', minHeight: 0 }}>

          {/* Description */}
          {description && (
            <div>
              <p className="text-xs uppercase tracking-[0.16em] mb-2"
                style={{ ...mono, color: '#756859' }}>Description</p>
              <p className="text-sm" style={{ color: '#5a3a2a', lineHeight: '1.7' }}>{description}</p>
            </div>
          )}

          {/* Prerequisites */}
          <div>
            <p className="text-xs uppercase tracking-[0.16em] mb-2"
              style={{ ...mono, color: '#756859' }}>Prerequisites</p>
            {!details ? (
              <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>
                {loadFailed || !course.id ? 'Not available' : 'Loading…'}
              </p>
            ) : prereqGroups.length === 0 ? (
              <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>None</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {prereqGroups.map((group, i) => (
                  <div key={i} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px' }}>
                    {group.courses.map((code, j) => (
                      <span key={code} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                        {j > 0 && <span className="text-xs" style={{ ...mono, color: '#756859' }}>or</span>}
                        <span
                          style={{
                            ...mono,
                            fontSize: '11px', fontWeight: 700,
                            color: '#7f1d1d',
                            backgroundColor: 'rgba(127,29,29,0.08)',
                            border: '1px solid rgba(127,29,29,0.18)',
                            borderRadius: '3px',
                            padding: '3px 8px',
                            letterSpacing: '0.06em',
                            textTransform: 'uppercase',
                          }}>
                          {code}
                        </span>
                      </span>
                    ))}
                    {group.corequisite && (
                      <span className="text-xs" style={{ ...mono, color: '#756859' }}>(can be taken the same semester)</span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Offered Terms */}
          {offered.length > 0 && (
            <div>
              <p className="text-xs uppercase tracking-[0.16em] mb-2"
                style={{ ...mono, color: '#756859' }}>Offered</p>
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {offered.map(term => {
                  const c = TERM_COLORS[term] ?? { bg: '#e8ddd4', text: '#4a2216' }
                  return (
                    <span key={term}
                      style={{
                        ...mono,
                        fontSize: '11px', fontWeight: 700,
                        color: c.text,
                        backgroundColor: c.bg,
                        borderRadius: '3px',
                        padding: '3px 10px',
                        letterSpacing: '0.08em',
                        textTransform: 'uppercase',
                      }}>
                      {term}
                    </span>
                  )
                })}
              </div>
            </div>
          )}

          {/* Satisfies */}
          {satisfies.length > 0 && (
            <div>
              <p className="text-xs uppercase tracking-[0.16em] mb-2"
                style={{ ...mono, color: '#756859' }}>Satisfies Requirement</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {satisfies.map(req => (
                  <span key={req}
                    style={{
                      ...mono,
                      fontSize: '11px',
                      color: '#4a2216',
                      backgroundColor: '#e8ddd4',
                      border: '1px solid #bfb2a5',
                      borderRadius: '3px',
                      padding: '3px 8px',
                      letterSpacing: '0.05em',
                    }}>
                    {req}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Workload: students' ratings, and this student's own */}
          {plan?.saveRating && course.id && <WorkloadSection course={course} plan={plan} />}

          {/* Instructors: who recently taught it, and their Rate My Professors ratings */}
          {course.id && <InstructorsSection courseId={course.id} />}

          {/* Transfer credit: counts the course as done in every plan */}
          {setTransfer && (
            <div style={{ borderTop: '1px solid #e0d6cc', paddingTop: '16px' }}>
              <p className="text-xs uppercase tracking-[0.16em] mb-2"
                style={{ ...mono, color: '#756859' }}>Transfer Credit</p>
              {isTransfer ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                  <span className="text-sm" style={{ color: '#15803d' }}>
                    ✓ You have transfer credit for this course
                  </span>
                  <button
                    onClick={() => setTransfer(false)}
                    title="Count this course as not yet taken, so it can be planned again"
                    style={{
                      ...mono, fontSize: '11px', letterSpacing: '0.06em',
                      padding: '6px 12px', borderRadius: '4px', cursor: 'pointer',
                      color: '#4a2216', backgroundColor: 'transparent', border: '1px solid #bfb2a5',
                    }}
                    onMouseEnter={e => { e.currentTarget.style.borderColor = '#7f1d1d'; e.currentTarget.style.color = '#7f1d1d' }}
                    onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5'; e.currentTarget.style.color = '#4a2216' }}
                  >
                    Undo transfer credit
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setTransfer(true)}
                  title="Counts as completed in every plan: transfer credit, AP, IB or concurrent enrollment"
                  style={{
                    ...mono, fontSize: '11px', letterSpacing: '0.06em',
                    padding: '6px 12px', borderRadius: '4px', cursor: 'pointer',
                    color: '#4a2216', backgroundColor: 'transparent', border: '1px solid #bfb2a5',
                  }}
                  onMouseEnter={e => { e.currentTarget.style.borderColor = '#7f1d1d'; e.currentTarget.style.color = '#7f1d1d' }}
                  onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5'; e.currentTarget.style.color = '#4a2216' }}
                >
                  Already met with transfer credit
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>,
    document.body,
  )
}

// How demanding students found the course, and a 1-5 rating (plus hours a week)
// for this student to add or change. Courses not in the plan load their own.
function WorkloadSection({ course, plan }) {
  const known = plan.workloadFor?.(course.id)
  const [loaded, setLoaded] = useState(null)
  const workload = known ?? loaded
  const [hours, setHours] = useState('')
  const [hoursFor, setHoursFor] = useState(null)   // the rating the hours field was filled from
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (known) return
    let live = true
    getWorkload([course.id]).then(rows => { if (live) setLoaded(rows[0] ?? null) }).catch(() => {})
    return () => { live = false }
  }, [course.id, known])

  // Fill the hours field from the student's saved rating once it arrives
  if (workload && hoursFor !== workload) {
    setHoursFor(workload)
    setHours(workload.my_hours_per_week != null ? String(workload.my_hours_per_week) : '')
  }

  const save = async difficulty => {
    setSaving(true)
    setError(null)
    try {
      const h = hours === '' ? null : Math.max(0, Math.min(60, Math.round(Number(hours))))
      setLoaded(await plan.saveRating(course.id, difficulty, difficulty == null ? null : h))
    } catch (err) {
      setError(err.message ?? "Couldn't save your rating.")
    } finally {
      setSaving(false)
    }
  }

  const mine = workload?.my_difficulty
  return (
    <div>
      <p className="text-xs uppercase tracking-[0.16em] mb-2" style={{ ...mono, color: '#756859' }}>Workload</p>
      {!workload ? (
        <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>Loading…</p>
      ) : (
        <>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
            <WorkloadMeter workload={workload} height={12} />
            <span className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.5 }}>{workloadSummary(workload).replace('Workload: ', '')}</span>
          </div>
          <p className="text-xs" style={{ ...mono, color: '#756859', marginBottom: '6px' }}>
            {mine ? 'Your rating' : 'Took it? Rate how demanding it was'}
          </p>
          <div role="radiogroup" aria-label="Your difficulty rating" style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', alignItems: 'center' }}>
            {[1, 2, 3, 4, 5].map(d => (
              <button key={d} type="button" role="radio" aria-checked={mine === d} disabled={saving}
                onClick={() => save(d)} title={DIFFICULTY_LABELS[d]}
                style={{
                  ...mono, width: '30px', height: '28px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px', fontWeight: 700,
                  border: `1px solid ${mine === d ? '#7f1d1d' : '#bfb2a5'}`,
                  color: mine === d ? '#f2ebe3' : '#4a2216', backgroundColor: mine === d ? '#7f1d1d' : 'transparent',
                }}>
                {d}
              </button>
            ))}
            <label style={{ ...mono, fontSize: '10px', color: '#756859', display: 'inline-flex', alignItems: 'center', gap: '4px', marginLeft: '8px' }}>
              <input type="number" min="0" max="60" value={hours} placeholder="—"
                onChange={e => setHours(e.target.value)}
                onBlur={() => { if (mine) save(mine) }}
                style={{ ...mono, width: '48px', padding: '4px 6px', fontSize: '11px', border: '1px solid #bfb2a5', borderRadius: '4px', backgroundColor: '#f8f4f0', color: '#4a2216' }} />
              hrs/week
            </label>
            {mine && (
              <button type="button" onClick={() => save(null)} disabled={saving}
                style={{ ...mono, fontSize: '10px', color: '#756859', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline', marginLeft: '4px' }}>
                Clear
              </button>
            )}
          </div>
          <p className="text-xs" style={{ ...mono, color: '#998b7e', marginTop: '6px', fontSize: '10px' }}>
            1 light · 3 typical · 5 very demanding. Ratings are anonymous averages.
          </p>
          {error && <p role="alert" style={{ ...mono, fontSize: '11px', color: '#7f1d1d', marginTop: '6px' }}>{error}</p>}
        </>
      )}
    </div>
  )
}

// Rate My Professors quality (1-5): green when good, amber middling, red poor
function ratingColors(rating) {
  if (rating >= 4) return { bg: 'rgba(21,128,61,0.12)', text: '#15803d', border: 'rgba(21,128,61,0.3)' }
  if (rating >= 3) return { bg: 'rgba(161,98,7,0.12)', text: '#a16207', border: 'rgba(161,98,7,0.3)' }
  return { bg: 'rgba(127,29,29,0.08)', text: '#7f1d1d', border: 'rgba(127,29,29,0.25)' }
}

const SHOWN_INSTRUCTORS = 4

// Who taught the course in recent terms (from the class schedule), each with
// their Rate My Professors rating and a link to their page there
function InstructorsSection({ courseId }) {
  const [instructors, setInstructors] = useState(null)   // null while loading
  const [loadFailed, setLoadFailed] = useState(false)
  const [showAll, setShowAll] = useState(false)

  useEffect(() => {
    let live = true
    getCourseInstructors(courseId)
      .then(rows => { if (live) setInstructors(rows) })
      .catch(() => { if (live) setLoadFailed(true) })
    return () => { live = false }
  }, [courseId])

  const linkStyle = { ...mono, fontSize: '10px', color: '#7f1d1d', textDecoration: 'underline', whiteSpace: 'nowrap' }
  const shown = showAll ? instructors : instructors?.slice(0, SHOWN_INSTRUCTORS)

  return (
    <div>
      <p className="text-xs uppercase tracking-[0.16em] mb-2" style={{ ...mono, color: '#756859' }}>Instructors</p>
      {!instructors ? (
        <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>{loadFailed ? 'Not available' : 'Loading…'}</p>
      ) : instructors.length === 0 ? (
        <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>No instructors listed in recent class schedules</p>
      ) : (
        <>
          <ul style={{ display: 'flex', flexDirection: 'column', gap: '8px', listStyle: 'none', margin: 0, padding: 0 }}>
            {shown.map(p => {
              const rated = p.avg_rating != null
              const c = rated ? ratingColors(p.avg_rating) : null
              const facts = rated && [
                `${p.num_ratings} rating${p.num_ratings !== 1 ? 's' : ''}`,
                p.avg_difficulty != null && `${p.avg_difficulty.toFixed(1)} difficulty`,
                p.would_take_again != null && `${Math.round(p.would_take_again)}% would take again`,
              ].filter(Boolean).join(' · ')
              return (
                <li key={p.name} style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
                  <span
                    title={rated ? 'Rate My Professors overall quality, out of 5' : undefined}
                    style={{
                      ...mono, flexShrink: 0, minWidth: '38px', textAlign: 'center',
                      fontSize: '12px', fontWeight: 700, borderRadius: '3px', padding: '3px 6px',
                      color: c?.text ?? '#998b7e', backgroundColor: c?.bg ?? 'transparent',
                      border: `1px solid ${c?.border ?? '#d6cabd'}`,
                    }}>
                    {rated ? p.avg_rating.toFixed(1) : '—'}
                  </span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap' }}>
                      <span className="text-sm font-bold" style={{ color: '#3d2215' }}>{p.name}</span>
                      <span style={{ ...mono, fontSize: '10px', color: '#998b7e' }}>{p.last_taught}</span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', flexWrap: 'wrap' }}>
                      <span className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.5 }}>
                        {rated ? facts
                          : p.rmp_url ? 'No ratings yet'
                          : p.rating_checked ? 'Not on Rate My Professors'
                          : 'Rating unavailable right now'}
                      </span>
                      <a href={p.rmp_url ?? p.search_url} target="_blank" rel="noopener noreferrer" style={linkStyle}>
                        {p.rmp_url ? 'Rate My Professors ↗' : 'Search RMP ↗'}
                      </a>
                    </div>
                  </div>
                </li>
              )
            })}
          </ul>
          {instructors.length > SHOWN_INSTRUCTORS && (
            <button type="button" onClick={() => setShowAll(s => !s)}
              style={{ ...mono, fontSize: '10px', color: '#756859', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline', padding: 0, marginTop: '8px' }}>
              {showAll ? 'Show fewer' : `Show all ${instructors.length}`}
            </button>
          )}
          <p className="text-xs" style={{ ...mono, color: '#998b7e', marginTop: '6px', fontSize: '10px' }}>
            Ratings from Rate My Professors, out of 5. Instructors from recent U class schedules.
          </p>
        </>
      )}
    </div>
  )
}
