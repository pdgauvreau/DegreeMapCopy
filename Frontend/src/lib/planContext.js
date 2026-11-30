import { createContext, useContext } from 'react'

// What the open plan knows about any course, for components deep in the page
// (e.g. the course info popup): which of the plan's requirements it satisfies.
export const PlanContext = createContext(null)

export const usePlan = () => useContext(PlanContext)
