// What a semester is: classes at the U, study abroad, or a gap (no classes:
// an internship, co-op or leave). Matches the backend's SemesterKind.
export const SEMESTER_KINDS = [
  {
    value: 'regular', label: 'Regular',
    blurb: 'Classes at the U.',
  },
  {
    value: 'abroad', label: 'Study abroad',
    blurb: 'Courses count once approved. Add the U course you expect credit for, or placeholder credits.',
    notePlaceholder: 'e.g. Utah Asia Campus, Korea',
  },
  {
    value: 'gap', label: 'Gap',
    blurb: 'No classes: an internship, co-op, work or time off. Keeps your timeline honest.',
    notePlaceholder: 'e.g. Summer internship at Adobe',
  },
]

export const kindInfo = kind => SEMESTER_KINDS.find(k => k.value === kind) ?? SEMESTER_KINDS[0]

// Study abroad's accent: the blue the course popup uses for Spring
export const ABROAD = { color: '#1d4f7f', tint: 'rgba(29,79,127,0.07)', border: 'rgba(29,79,127,0.35)' }

// A semester's credits: its courses, plus any study abroad placeholder credits
export const semesterCredits = sem =>
  sem.courses.reduce((n, c) => n + c.credits, 0) +
  (sem.slots ?? []).reduce((n, s) => n + (s.is_placeholder ? s.credits : 0), 0)
