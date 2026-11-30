import { mono, progress } from '../constants/theme'
import { FULL_TIME_MIN } from '../constants/planEditorData'
import { ABROAD, semesterCredits } from '../constants/semesterKinds'

/* At-a-glance numbers for the year on screen, above its semesters:

     19 cr      FALL 8 ▬   SPRING 11 ▬   SUMMER —      ● 8 done  ● 11 planned    ⚠ 2 below full time

   Each term's meter fills toward FULL_TIME_MIN, and turns red when a
   full-time semester falls short of it. */

const sum = (list, f) => list.reduce((n, x) => n + f(x), 0)
// Courses plus study abroad placeholder credits
const semCredits = semesterCredits

export default function YearSummary({ row, terms, prereqIssues }) {
  const sems = row.cells.flatMap(c => c.sems)
  const courses = sems.flatMap(s => s.courses)
  const total = sum(sems, semCredits)
  const done  = sum(courses, c => (c.status === 'completed' ? c.credits : 0))
  const short = sems.filter(s => s.kind !== 'gap' && s.is_full_time !== false && semCredits(s) > 0 && semCredits(s) < FULL_TIME_MIN).length
  const prereqs = sems.reduce((n, s) => n + s.courses.filter(c => c.status !== 'completed' && prereqIssues?.get(`${s.id}:${c.id}`)?.length > 0).length, 0)

  return (
    <div aria-live="polite" style={{ ...mono, display: 'flex', alignItems: 'center', gap: '26px', minWidth: 0, flexWrap: 'wrap', rowGap: '8px' }}>
      {/* Year total */}
      <p style={{ display: 'flex', alignItems: 'baseline', gap: '6px', whiteSpace: 'nowrap' }}>
        <span style={{ fontSize: '24px', fontWeight: 700, color: '#4a2216', lineHeight: 1 }}>{total}</span>
        <span style={{ fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.16em', color: '#756859' }}>
          cr this year
        </span>
      </p>

      <Divider />

      {/* Per term */}
      <div style={{ display: 'flex', gap: '20px' }}>
        {row.cells.map(cell => {
          const label = terms.find(t => t.term === cell.term).label
          const credits = sum(cell.sems, semCredits)
          const gap = cell.sems.length > 0 && cell.sems.every(s => s.kind === 'gap')
          const abroad = cell.sems.some(s => s.kind === 'abroad')
          const fullTime = cell.sems.some(s => s.kind !== 'gap' && s.is_full_time !== false)
          const isShort = fullTime && credits > 0 && credits < FULL_TIME_MIN
          const none = cell.sems.length === 0
          return (
            <div key={cell.term} title={isShort ? `Full time needs ${FULL_TIME_MIN}+ credits` : undefined}
              style={{ display: 'flex', flexDirection: 'column', gap: '5px', minWidth: '64px' }}>
              <p style={{ display: 'flex', alignItems: 'baseline', gap: '6px', whiteSpace: 'nowrap' }}>
                <span style={{ fontSize: '9px', textTransform: 'uppercase', letterSpacing: '0.16em', color: '#756859' }}>{label}</span>
                <span style={{ fontSize: gap ? '9px' : '12px', fontWeight: 700, color: isShort ? '#b91c1c' : none || gap ? '#b3a79c' : '#4a2216',
                  textTransform: gap ? 'uppercase' : undefined, letterSpacing: gap ? '0.1em' : undefined }}>
                  {none ? '—' : gap ? 'Gap' : credits}
                </span>
                {abroad && (
                  <span style={{ fontSize: '8px', textTransform: 'uppercase', letterSpacing: '0.1em', color: ABROAD.color, fontWeight: 700 }}>Abroad</span>
                )}
                {!none && !gap && !fullTime && (
                  <span style={{ fontSize: '8px', textTransform: 'uppercase', letterSpacing: '0.1em', color: '#998b7e' }}>Part time</span>
                )}
              </p>
              <span style={{ height: '3px', borderRadius: '2px', backgroundColor: none ? 'rgba(203,188,173,0.4)' : progress.track, overflow: 'hidden' }}>
                <span style={{
                  display: 'block', height: '100%', borderRadius: '2px',
                  width: `${Math.min(100, (credits / FULL_TIME_MIN) * 100)}%`,
                  backgroundColor: isShort ? '#dc2626' : '#4a2216',
                  transition: 'width 0.4s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.2s',
                }} />
              </span>
            </div>
          )
        })}
      </div>

      {total > 0 && <>
        <Divider />

        {/* Completed vs still planned */}
        <div style={{ display: 'flex', gap: '14px', fontSize: '10px', color: '#756859', whiteSpace: 'nowrap' }}>
          <Dot color={progress.completed}>{done} cr done</Dot>
          <Dot color={progress.planned}>{total - done} cr planned</Dot>
        </div>
      </>}

      {/* Problems in this year, if any */}
      {(short > 0 || prereqs > 0) && (
        <div style={{ display: 'flex', gap: '12px', fontSize: '10px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: '#b91c1c', whiteSpace: 'nowrap' }}>
          {short > 0 && <span>⚠ {short} below full time</span>}
          {prereqs > 0 && <span>⚠ {prereqs} missing prereq{prereqs === 1 ? '' : 's'}</span>}
        </div>
      )}
    </div>
  )
}

function Divider() {
  return <span aria-hidden="true" style={{ width: '1px', alignSelf: 'stretch', minHeight: '24px', backgroundColor: '#ddd3c9' }} />
}

function Dot({ color, children }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
      <span aria-hidden="true" style={{ width: '7px', height: '7px', borderRadius: '50%', backgroundColor: color }} />
      {children}
    </span>
  )
}
