// Course workload: students' 1-5 difficulty ratings, averaged (or estimated
// from the course level when nobody has rated it). A semester's effort score
// weights each course's credits by its difficulty, with 3 ("typical") counting
// at face value: 15 credits of 4/5 courses take the effort of about 20.

export const TYPICAL_DIFFICULTY = 3

export const DIFFICULTY_LABELS = ['', 'Light', 'Manageable', 'Typical', 'Demanding', 'Very demanding']

// The semester's courses' credits, weighted by difficulty. null until any are known.
export function semesterEffort(courses, workloadFor) {
  let effort = 0
  let known = false
  for (const c of courses) {
    const w = workloadFor?.(c.id)
    if (c.status === 'completed') continue
    if (w) known = true
    effort += c.credits * (w ? w.difficulty / TYPICAL_DIFFICULTY : 1)
  }
  return known ? Math.round(effort) : null
}

// "Demanding (3.8/5) from 12 student ratings · ~9 hrs/week outside class"
export function workloadSummary(w) {
  if (!w) return ''
  const level = DIFFICULTY_LABELS[Math.round(w.difficulty)] ?? ''
  const source = w.estimated
    ? 'estimated from the course level (no student ratings yet)'
    : `from ${w.rating_count} student rating${w.rating_count === 1 ? '' : 's'}`
  const hours = w.hours_per_week != null ? ` · ~${w.hours_per_week} hrs/week outside class` : ''
  return `Workload: ${level} (${w.difficulty}/5), ${source}${hours}`
}

// Colour for a difficulty: green when light, amber in the middle, red when heavy
export function difficultyColor(d) {
  if (d >= 4) return '#b91c1c'
  if (d >= 3) return '#c98a12'
  return '#15803d'
}
