import { mono } from '../../constants/theme'

const TERM_ORDER = {
  spring: 1,
  summer: 2,
  fall: 3,
}

function getSemesterYear(semester) {
  if (semester._year) return semester._year

  const match = semester.term?.match(/\d{4}/)
  return match ? Number(match[0]) : 'Other'
}

function getTermOrder(semester) {
  const term = semester._term ?? semester.term?.split(' ')[0]?.toLowerCase()
  return TERM_ORDER[term] ?? 99
}

export default function PlanPdf({ planName, semesters = [] }) {
  const semestersByYear = semesters.reduce((groups, semester) => {
    const year = getSemesterYear(semester)

    if (!groups[year]) {
      groups[year] = []
    }

    groups[year].push(semester)
    return groups
  }, {})

  const years = Object.keys(semestersByYear).sort((a, b) => Number(a) - Number(b))

  return (
    <main
      className="print-only"
      style={{
        maxWidth: '1500px',
        margin: '0 auto',
        padding: '32px',
        backgroundColor: '#f2ebe3',
        color: '#4a2216',
      }}
    >
      {planName && (
        <h1
          style={{
            ...mono,
            margin: '0 0 32px',
            fontSize: '22px',
            fontWeight: 700,
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
          }}
        >
          {planName}
        </h1>
      )}

      {years.map(year => {
        const yearSemesters = [...semestersByYear[year]].sort(
          (first, second) => getTermOrder(first) - getTermOrder(second)
        )

        return (
          <section
            key={year}
            style={{
              marginBottom: '32px',
              breakInside: 'avoid',
            }}
          >
            <p
              style={{
                ...mono,
                margin: '0 0 10px',
                color: '#756859',
                fontSize: '11px',
                fontWeight: 700,
                letterSpacing: '0.14em',
                textTransform: 'uppercase',
              }}
            >
              {year}
            </p>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, minmax(220px, 1fr))',                gap: '16px',
                alignItems: 'start',
              }}
            >
              {yearSemesters.map(semester => {
                const credits = semester.courses.reduce(
                  (total, course) => total + Number(course.credits ?? 0),
                  0
                )

                return (
                  <section
                    key={semester.id}
                    style={{
                      border: '1px solid #998b7e',
                      borderRadius: '8px',
                      overflow: 'hidden',
                      backgroundColor: 'rgba(242,235,227,0.5)',
                      breakInside: 'avoid',
                    }}
                  >
                    {/* Semester name block */}
                    <header
                      style={{
                        padding: '10px 14px',
                        borderBottom: '1px solid #998b7e',
                        display: 'flex',
                        justifyContent: 'space-between',
                        gap: '8px',
                        backgroundColor: 'rgba(196,184,172,0.18)',
                      }}
                    >
                      <span
                        style={{
                          ...mono,
                          fontSize: '11px',
                          fontWeight: 700,
                          textTransform: 'uppercase',
                          letterSpacing: '0.06em',
                        }}
                      >
                        {semester.term}
                      </span>

                      <span
                        style={{
                          ...mono,
                          color: '#756859',
                          fontSize: '10px',
                          fontWeight: 700,
                          whiteSpace: 'nowrap',
                        }}
                      >
                        {credits} cr
                      </span>
                    </header>

                    {/* Course blocks */}
                    <div
                      style={{
                        padding: '10px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '7px',
                      }}
                    >
                      {semester.courses.length === 0 ? (
                        <p
                          style={{
                            ...mono,
                            margin: 0,
                            padding: '8px',
                            color: '#756859',
                            fontSize: '10px',
                            textAlign: 'center',
                            textTransform: 'uppercase',
                          }}
                        >
                          No courses planned
                        </p>
                      ) : (
                        semester.courses.map(course => {
                          const showName =
                            course.name &&
                            course.name.trim() !== course.code

                          return (
                            <div
                              key={course.id}
                              style={{
                                padding: '9px 12px',
                                borderLeft: '4px solid #7f1d1d',
                                borderRadius: '5px',
                                backgroundColor: 'rgba(255,255,255,0.55)',
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'flex-start',
                                gap: '8px',
                              }}
                            >
                              <div style={{ minWidth: 0 }}>
                                <p
                                  style={{
                                    ...mono,
                                    margin: 0,
                                    color: '#4a2216',
                                    fontSize: '11px',
                                    fontWeight: 700,
                                    lineHeight: 1.5,
                                    letterSpacing: '0.05em',
                                  }}
                                >
                                  {course.code}
                                </p>

                                {showName && (
                                  <p
                                    style={{
                                      margin: 0,
                                      color: '#756859',
                                      fontSize: '11px',
                                      lineHeight: 1.4,
                                    }}
                                  >
                                    {course.name}
                                  </p>
                                )}
                              </div>

                              <span
                                style={{
                                  ...mono,
                                  color: '#756859',
                                  fontSize: '10px',
                                  fontWeight: 700,
                                  whiteSpace: 'nowrap',
                                }}
                              >
                                {course.credits} cr
                              </span>
                            </div>
                          )
                        })
                      )}
                    </div>
                  </section>
                )
              })}
            </div>
          </section>
        )
      })}
    </main>
  )
}