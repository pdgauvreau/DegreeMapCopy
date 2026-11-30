import { useSyncExternalStore } from 'react'

// Every change in the plan editor is sent to the server as it happens, so
// "saving" means a change is in flight and "saved" means they've all landed.
// A change the server turns down on purpose (unmet prerequisites, a course
// already in the plan) isn't a failed save -- nothing was saved, and the page
// explains why -- so only network errors and server faults count as failures.

let pending = 0
let state = { status: 'idle', at: null }
const listeners = new Set()

const set = next => {
  state = next
  listeners.forEach(listener => listener())
}

export class ServerFault extends Error {}

export function trackSave(promise) {
  pending += 1
  set({ ...state, status: 'saving' })
  return promise.then(
    value => {
      pending -= 1
      if (pending === 0) set({ status: 'saved', at: new Date() })
      return value
    },
    err => {
      pending -= 1
      const failed = err instanceof ServerFault || err instanceof TypeError   // TypeError: the network
      if (failed) set({ status: 'error', at: new Date() })
      else if (pending === 0) set({ status: state.status === 'error' ? 'error' : 'saved', at: state.at ?? new Date() })
      throw err
    },
  )
}

const subscribe = listener => {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useSaveStatus() {
  return useSyncExternalStore(subscribe, () => state)
}
