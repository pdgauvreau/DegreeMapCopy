import { mono } from '../constants/theme'

/* Courses from removed semesters, waiting to be placed again. Shown under the
   plan only when there are any: drag one onto a semester, or × to drop it
   from the plan. */
export default function UnscheduledTray({ courses, onDragStart, onDragEnd, onRemove }) {
  if (courses.length === 0) return null
  const credits = courses.reduce((n, c) => n + c.credits, 0)

  return (
    <section aria-label="Unscheduled courses" style={{
      margin: '10px 40px 16px 0', padding: '10px 14px',
      border: '1px dashed #b8aca2', borderRadius: '6px', backgroundColor: 'rgba(242,235,227,0.6)',
    }}>
      <p className="uppercase" style={{ ...mono, fontSize: '10px', letterSpacing: '0.14em', color: '#756859', marginBottom: '8px' }}>
        Unscheduled · {courses.length} course{courses.length === 1 ? '' : 's'}, {credits} cr
        <span style={{ textTransform: 'none', letterSpacing: 0, marginLeft: '10px', color: '#998b7e' }}>
          drag back into a semester
        </span>
      </p>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
        {courses.map(course => (
          <div
            key={course.id}
            draggable
            onDragStart={e => { e.dataTransfer.effectAllowed = 'move'; onDragStart(course) }}
            onDragEnd={onDragEnd}
            title={course.name}
            style={{
              ...mono, display: 'inline-flex', alignItems: 'center', gap: '8px',
              padding: '5px 8px 5px 10px', fontSize: '10px', cursor: 'grab',
              backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '4px',
            }}
          >
            <span className="uppercase" style={{ fontWeight: 700, color: '#4a2216', letterSpacing: '0.06em' }}>{course.code}</span>
            <span style={{ color: '#756859' }}>{course.credits}cr</span>
            <button
              onClick={() => onRemove(course)}
              title="Remove from the plan"
              aria-label={`Remove ${course.code} from the plan`}
              style={{ background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: '#756859', lineHeight: 1 }}
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </section>
  )
}
