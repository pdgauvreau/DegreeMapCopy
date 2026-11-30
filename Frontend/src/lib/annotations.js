import { createContext, useContext } from 'react'

/* Advisor notes on the plan on screen, for the note buttons on courses and
   semesters. The value:
     notes        every note on the plan
     newIds       Set of note ids the student hasn't seen before this visit
     canWrite     the advisor's view: notes can be added and deleted
     canResolve   the student's view: notes can be marked done
     add(target, authorName, body), remove(note), resolve(note, resolved)
     labelFor(note) e.g. "CS 2420 · Fall 2026", for the plan-wide list
   null when the page has no notes (e.g. the read-only share link). */
export const AnnotationContext = createContext(null)

export const useAnnotations = () => useContext(AnnotationContext)

// The notes on one target: a course (wherever it's planned now), a semester, or the whole plan
export function notesFor(notes, { semesterId = null, courseId = null }) {
  if (courseId != null) return notes.filter(n => n.course_id === courseId)
  if (semesterId != null) return notes.filter(n => n.semester_id === semesterId && n.course_id == null)
  return notes
}
