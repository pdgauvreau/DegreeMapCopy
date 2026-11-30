export const INITIAL_SEMESTERS = [
  {
    year: 1,
    fall: { id: 'sem-1-fall', term: 'Fall 2023', courses: [
      { id: 1, code: 'CS 1400', name: 'Intro to Programming', credits: 4, status: 'completed' },
      { id: 2, code: 'MATH 1210', name: 'Calculus I', credits: 4, status: 'completed' },
      { id: 3, code: 'WRTG 2010', name: 'Writing & Rhetoric', credits: 3, status: 'completed' },
    ]},
    spring: { id: 'sem-1-spring', term: 'Spring 2024', courses: [
      { id: 4, code: 'CS 1410', name: 'Object-Oriented Programming', credits: 4, status: 'completed' },
      { id: 5, code: 'MATH 1220', name: 'Calculus II', credits: 4, status: 'completed' },
      { id: 6, code: 'CS 2100', name: 'Discrete Structures', credits: 3, status: 'completed' },
    ]},
  },
  {
    year: 2,
    fall: { id: 'sem-2-fall', term: 'Fall 2024', courses: [
      { id: 7, code: 'CS 2420', name: 'Algorithms & Data Structures', credits: 4, status: 'in-progress' },
      { id: 8, code: 'MATH 2270', name: 'Linear Algebra', credits: 4, status: 'in-progress' },
      { id: 9, code: 'CS 3500', name: 'Software Practice I', credits: 4, status: 'planned' },
    ]},
    spring: { id: 'sem-2-spring', term: 'Spring 2025', courses: [
      { id: 10, code: 'CS 3200', name: 'Introduction to HCI', credits: 3, status: 'planned' },
      { id: 11, code: 'CS 4400', name: 'Computer Systems', credits: 4, status: 'planned' },
      { id: 12, code: 'MATH 2280', name: 'Differential Equations', credits: 4, status: 'planned' },
    ]},
  },
  {
    year: 3,
    fall: { id: 'sem-3-fall', term: 'Fall 2025', courses: [
      { id: 13, code: 'CS 4150', name: 'Algorithms', credits: 3, status: 'planned' },
      { id: 14, code: 'CS 5350', name: 'Machine Learning', credits: 3, status: 'planned' },
      { id: 15, code: 'CS 4480', name: 'Computer Networks', credits: 3, status: 'planned' },
    ]},
    spring: { id: 'sem-3-spring', term: 'Spring 2026', courses: [
      { id: 16, code: 'CS 4530', name: 'Software Engineering', credits: 3, status: 'planned' },
      { id: 17, code: 'CS 5460', name: 'Operating Systems', credits: 3, status: 'planned' },
      { id: 18, code: 'CS 4xxx', name: 'CS Elective', credits: 3, status: 'planned' },
    ]},
  },
  {
    year: 4,
    fall: { id: 'sem-4-fall', term: 'Fall 2026', courses: [
      { id: 19, code: 'CS 4964', name: 'Senior Capstone I', credits: 3, status: 'planned' },
      { id: 20, code: 'CS 4xxx', name: 'CS Elective', credits: 3, status: 'planned' },
      { id: 21, code: 'PHIL 3050', name: 'Ethics in Computing', credits: 3, status: 'planned' },
    ]},
    spring: { id: 'sem-4-spring', term: 'Spring 2027', courses: [
      { id: 22, code: 'CS 4965', name: 'Senior Capstone II', credits: 3, status: 'planned' },
      { id: 23, code: 'CS 4xxx', name: 'CS Elective', credits: 3, status: 'planned' },
    ]},
  },
]

export const REQUIREMENTS = [
  { label: 'CS Core', completed: 15, total: 48 },
  { label: 'Mathematics', completed: 12, total: 18 },
  { label: 'Gen Ed / Breadth', completed: 6, total: 24 },
  { label: 'Upper Division CS', completed: 0, total: 18 },
  { label: 'CS Electives', completed: 0, total: 12 },
]

// Course cards are light tints with a solid status-coloured left edge, so
// the canvas stays calm and red prerequisite warnings are what stands out.
// Edge colours match the progress bars (theme.js `progress`).
export const STATUS = {
  completed:     { bg: '#e4f1e8', edge: '#15803d', text: '#14532d', label: 'Completed' },
  'in-progress': { bg: '#f7e9dc', edge: '#b05c20', text: '#6b3410', label: 'In Progress' },
  planned:       { bg: '#e6eef9', edge: '#2f7fd6', text: '#1e3a5f', label: 'Planned' },
}

// Credits a bachelor's degree needs: the CS, DS and SD requirement sheets all say 122
export const TOTAL_REQUIRED = 122

// Fewest credits that count as a full-time semester
export const FULL_TIME_MIN = 12

// More than this in one semester gets a "heavy load" caution (advisors' usual limit)
export const HEAVY_LOAD = 18
