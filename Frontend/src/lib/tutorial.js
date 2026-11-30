// The onboarding tutorial: whether this user has finished (or skipped) it,
// and the plan editor's signals that a step's action just happened.

const DONE_KEY = email => `degreemap.tutorialDone.${email}`

// Remembered in this browser, per account, so a second student on the same
// computer still gets the tour
export function isTutorialDone(email) {
  try { return localStorage.getItem(DONE_KEY(email)) === 'true' } catch { return false }
}

export function markTutorialDone(email) {
  try { localStorage.setItem(DONE_KEY(email), 'true') } catch { /* private window: just don't remember */ }
}

// 'program-added' | 'course-added' ({ courseId }) | 'course-moved' |
// 'conflict-opened' | 'plan-check-opened'
export const tutorialEvents = new EventTarget()

export function tutorialEvent(type, detail) {
  tutorialEvents.dispatchEvent(new CustomEvent(type, { detail }))
}
