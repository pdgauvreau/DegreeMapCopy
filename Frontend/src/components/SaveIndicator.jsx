import { useEffect, useState } from 'react'
import { mono } from '../constants/theme'
import { useSaveStatus } from '../lib/saveStatus'

const ago = at => {
  const s = Math.round((Date.now() - at.getTime()) / 1000)
  if (s < 10) return 'just now'
  if (s < 60) return `${s}s ago`
  const m = Math.round(s / 60)
  return m < 60 ? `${m} min ago` : at.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
}

// "Saving…" / "✓ Saved just now" / "Couldn't save" in the plan editor header
export default function SaveIndicator() {
  const { status, at } = useSaveStatus()
  const [, tick] = useState(0)
  // Keep "2 min ago" current
  useEffect(() => {
    if (status !== 'saved') return
    const id = setInterval(() => tick(n => n + 1), 15000)
    return () => clearInterval(id)
  }, [status])

  if (status === 'idle') return null
  const look = {
    saving: { color: '#998b7e', text: 'Saving…' },
    saved:  { color: '#15803d', text: `✓ Saved ${at ? ago(at) : ''}` },
    error:  { color: '#b91c1c', text: '⚠ Couldn’t save — check your connection' },
  }[status]

  return (
    <span
      role="status"
      aria-live="polite"
      title={status === 'error'
        ? 'Your last change didn’t reach the server and was undone. Try it again once you’re back online.'
        : at ? `Last saved ${at.toLocaleTimeString()}` : undefined}
      className="text-xs whitespace-nowrap"
      style={{ ...mono, color: look.color, transition: 'color 0.2s' }}
    >
      {look.text}
    </span>
  )
}
