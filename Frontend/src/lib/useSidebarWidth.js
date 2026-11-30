import { useState } from 'react'

export const SIDEBAR_DEFAULT = 300
export const SIDEBAR_MIN = 200
export const SIDEBAR_MAX = 520
const STORAGE_KEY = 'degreemap.sidebarWidth'

const clamp = w => Math.max(SIDEBAR_MIN, Math.min(SIDEBAR_MAX, w))

// The plan editor sidebar's width, remembered in this browser between visits
export function useSidebarWidth() {
  const [width, setWidth] = useState(() => {
    try {
      const saved = Number(localStorage.getItem(STORAGE_KEY))
      return saved ? clamp(saved) : SIDEBAR_DEFAULT
    } catch {
      return SIDEBAR_DEFAULT
    }
  })
  const save = w => {
    const next = clamp(w)
    setWidth(next)
    try { localStorage.setItem(STORAGE_KEY, String(next)) } catch { /* private window: just don't remember */ }
  }
  return [width, save]
}

const COLLAPSED_KEY = 'degreemap.sidebarCollapsed'

// Whether the sidebar is hidden, remembered in this browser between visits
export function useSidebarCollapsed() {
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem(COLLAPSED_KEY) === 'true' } catch { return false }
  })
  const save = value => {
    setCollapsed(value)
    try { localStorage.setItem(COLLAPSED_KEY, String(value)) } catch { /* private window: just don't remember */ }
  }
  return [collapsed, save]
}
