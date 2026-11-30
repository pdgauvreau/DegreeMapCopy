// The catalog's "Semesters Typically Offered" text (courses.terms_offered),
// e.g. "Fall and Spring", "All Terms", "Spring Odd Year", as labels for the
// course info modal: ['Fall', 'Spring'], ['Fall', 'Spring', 'Summer'],
// ['Spring', 'Odd years']. Undefined when the catalog doesn't say, so the
// modal falls back to its own data.
export function offeredTermLabels(termsOffered) {
  const text = termsOffered?.trim().toLowerCase()
  if (!text || text === '-') return undefined
  if (text === 'all terms') return ['Fall', 'Spring', 'Summer']

  const match = text.match(/^(.+?)(?: (odd|even) year)?$/)
  const terms = match[1].split(' and ').map(t => t.charAt(0).toUpperCase() + t.slice(1))
  return match[2] ? [...terms, match[2] === 'odd' ? 'Odd years' : 'Even years'] : terms
}
