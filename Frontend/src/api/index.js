import { supabase } from '../lib/supabaseClient'
import { trackSave, ServerFault } from '../lib/saveStatus'

// The deployed backend comes from VITE_API_URL; local dev falls back to localhost
const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function send(path, options) {
  const { data: { session } } = await supabase.auth.getSession()

  const res = await fetch(`${BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(session && { Authorization: `Bearer ${session.access_token}` }),
    },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    const message = err.detail ?? err.message ?? `Request failed: ${res.status}`
    // A server fault is a failed save; a 4xx is the server declining on purpose
    throw res.status >= 500 ? new ServerFault(message) : new Error(message)
  }
  if (res.status === 204) return null
  return res.json()
}

// Changes (anything but GET) feed the header's "Saving… / Saved" indicator
function request(path, options = {}) {
  const changes = options.method && options.method !== 'GET'
  return changes ? trackSave(send(path, options)) : send(path, options)
}

// ── Plans ─────────────────────────────────────────────────────
export const getPlans       = ()                 => request('/plans/')
export const getPlanById    = (planId)           => request(`/plans/${planId}`)
// options: { semesterCount, startTerm, startYear, templateId } -- all optional
export const createPlan     = (name, { semesterCount, startTerm, startYear, templateId } = {}) =>
  request('/plans/', { method: 'POST', body: JSON.stringify({
    name,
    ...(semesterCount && { semester_count: semesterCount, start_term: startTerm, start_year: startYear }),
    ...(templateId != null && { template_id: templateId }),
  }) })
export const getPlanTemplates = ()               => request('/plans/templates')
export const deletePlan     = (planId)           => request(`/plans/${planId}`, { method: 'DELETE' })
export const duplicatePlan  = (planId)           => request(`/plans/${planId}/duplicate`, { method: 'POST' })
export const renamePlan     = (planId, name)     => request(`/plans/${planId}?new_name=${encodeURIComponent(name)}`, { method: 'PUT' })
export const getPlanPrograms    = (planId)                   => request(`/plans/${planId}/programs`)
export const addProgramToPlan   = (planId, programId)        => request(`/plans/${planId}/programs/${programId}`, { method: 'PUT' })
export const removeProgramFromPlan = (planId, programId)     => request(`/plans/${planId}/programs/${programId}`, { method: 'DELETE' })
export const createShareLink = (planId)                      => request(`/plans/${planId}/share-link`, { method: 'POST' })
export const getSharedPlan = (token)                         => request(`/plans/shared/${encodeURIComponent(token)}`)
// Advisor notes: the student's advisor link and their plan's notes; the advisor's view (the link is the access)
export const createAdvisorLink  = (planId)                   => request(`/plans/${planId}/advisor-link`, { method: 'POST' })
export const getAnnotations     = (planId)                   => request(`/plans/${planId}/annotations`)
export const markAnnotationsSeen = (planId)                  => send(`/plans/${planId}/annotations/seen`, { method: 'POST' })
export const resolveAnnotation  = (planId, noteId, resolved) => request(`/plans/${planId}/annotations/${noteId}`, { method: 'PATCH', body: JSON.stringify({ resolved }) })
export const getUnseenAnnotationCounts = ()                  => request('/plans/annotations/unseen')
export const getAdvisedPlan     = (token)                    => request(`/plans/advise/${encodeURIComponent(token)}`)
export const addAnnotation      = (token, body)              => request(`/plans/advise/${encodeURIComponent(token)}/annotations`, { method: 'POST', body: JSON.stringify(body) })
export const deleteAnnotation   = (token, noteId)            => request(`/plans/advise/${encodeURIComponent(token)}/annotations/${noteId}`, { method: 'DELETE' })
// Suggested complete plans (nothing is saved, so not a "save" for the header indicator), and saving one as a new plan
export const generatePlans = (planId, body)                  => send(`/plans/${planId}/generate`, { method: 'POST', body: JSON.stringify(body) })
export const applyGeneratedPlan = (planId, body)             => request(`/plans/${planId}/generate/apply`, { method: 'POST', body: JSON.stringify(body) })
// The Unscheduled holding tray: courses from removed semesters
export const getUnscheduled     = (planId)                   => request(`/plans/${planId}/unscheduled`)
export const removeUnscheduled  = (planId, courseId)         => request(`/plans/${planId}/unscheduled/${courseId}`, { method: 'DELETE' })

// ── Workload ──────────────────────────────────────────────────
// Students' difficulty ratings, averaged (estimated from the level when there are none)
export const getWorkload        = (courseIds)                => request(`/workload/?${courseIds.map(id => `course_ids=${id}`).join('&')}`)
export const rateCourse         = (courseId, difficulty, hoursPerWeek) =>
  request(`/workload/${courseId}/rating`, { method: 'PUT', body: JSON.stringify({ difficulty, hours_per_week: hoursPerWeek }) })
export const clearCourseRating  = (courseId)                 => request(`/workload/${courseId}/rating`, { method: 'DELETE' })

// ── Semesters ─────────────────────────────────────────────────
export const getSemesters          = (planId)                  => request(`/semesters/?plan_id=${planId}`)
export const createSemester        = (body)                    => request('/semesters/', { method: 'POST', body: JSON.stringify(body) })
export const updateSemester        = (semesterId, body)        => request(`/semesters/${semesterId}`, { method: 'PUT', body: JSON.stringify(body) })
export const deleteSemester        = (semesterId)              => request(`/semesters/${semesterId}`, { method: 'DELETE' })
export const addCourseToSemester   = (semesterId, courseId, { ignorePrereqs = false } = {}) =>
  request(`/semesters/${semesterId}/courses/${courseId}${ignorePrereqs ? '?ignore_prereqs=true' : ''}`, { method: 'PUT' })
export const moveCourseToSemester  = (semesterId, courseId, fromSemesterId, { ignorePrereqs = false } = {}) =>
  request(`/semesters/${semesterId}/courses/${courseId}/move?from_semester_id=${fromSemesterId}${ignorePrereqs ? '&ignore_prereqs=true' : ''}`, { method: 'PUT' })
export const removeCourseFromSem   =(semesterId, courseId)    => request(`/semesters/${semesterId}/courses/${courseId}`, { method: 'DELETE' })
export const setSemesterFullTime   = (semesterId, isFullTime)  => request(`/semesters/${semesterId}/full-time`, { method: 'PATCH', body: JSON.stringify({ is_full_time: isFullTime }) })
export const getPrereqIssues       = (planId)                  => request(`/semesters/prereq-issues?plan_id=${planId}`)
// kind: 'regular' | 'abroad' (study abroad) | 'gap' (no classes); note e.g. "Utah Asia Campus, Korea"
export const setSemesterKind       = (semesterId, kind, note)  => request(`/semesters/${semesterId}/kind`, { method: 'PATCH', body: JSON.stringify({ kind, note }) })
// A study abroad course's equivalency approved by the study abroad office (or not yet)
export const setAbroadApproval     = (semesterId, courseId, approved) => request(`/semesters/${semesterId}/courses/${courseId}/approval`, { method: 'PATCH', body: JSON.stringify({ approved }) })
// Study abroad credits not matched to a U course yet; they count toward credits
export const addPlaceholder        = (semesterId, label, credits) => request(`/semesters/${semesterId}/placeholders`, { method: 'POST', body: JSON.stringify({ label, credits }) })
// Open slots from a premade track ("Gen Ed (DV)", "CS Elective")
export const getSlotOptions        = (slotId)                  => request(`/slots/${slotId}/options`)
export const fillSlot              = (slotId, courseId, { ignorePrereqs = false } = {}) =>
  request(`/slots/${slotId}/course/${courseId}${ignorePrereqs ? '?ignore_prereqs=true' : ''}`, { method: 'PUT' })
export const deleteSlot            = (slotId)                  => request(`/slots/${slotId}`, { method: 'DELETE' })
export const getTermWarnings       = (planId)                  => request(`/semesters/term-warnings?plan_id=${planId}`)

// ── Programs ──────────────────────────────────────────────────
export const getPrograms            = ()            => request('/programs/')
export const getProgramRequirements = (programId)   => request(`/programs/${programId}/requirements`)

// ── General education ─────────────────────────────────────────
// [{ code, name, group: 'general_education' | 'bachelors', required_credits, courses }]
export const getGenEdRequirements   = ()            => request('/gen-ed/requirements')
// Honors and experiential learning (capstone, community-engaged learning, internship, study abroad credits)
export const getSpecialRequirements = ()            => request('/special-requirements/')

// ── Courses ───────────────────────────────────────────────────
export const getCourse      = (courseId)                       => request(`/courses/${courseId}`)
// Who recently taught it (latest term first), with their Rate My Professors ratings
export const getCourseInstructors = (courseId)                 => request(`/courses/${courseId}/instructors`)
export const searchCourses  = (query, department)              =>
  request(`/courses/search?query=${encodeURIComponent(query)}${department ? `&department=${department}` : ''}`)
export const createCourse   = (course)                          => request('/courses/', { method: 'POST', body: JSON.stringify(course) })

// ── Completed courses ────────────────────────────────────────────
export const getCompletedCourses    = ()            => request('/users/me/completed-courses')
export const addCompletedCourse     = (courseId)    => request(`/users/me/completed-courses/${courseId}`, { method: 'POST' })
export const removeCompletedCourse  = (courseId)    => request(`/users/me/completed-courses/${courseId}`, { method: 'DELETE' })
// Courses the student already has transfer credit for (also AP, IB, concurrent enrollment)
export const getTransferCredits     = ()            => request('/users/me/transfer-credits')
export const addTransferCredit      = (courseId)    => request(`/users/me/transfer-credits/${courseId}`, { method: 'PUT' })
export const removeTransferCredit   = (courseId)    => request(`/users/me/transfer-credits/${courseId}`, { method: 'DELETE' })
