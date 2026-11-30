import { useState, useEffect, useRef } from 'react'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

const itemStyle = {
  ...mono,
  width: '100%', padding: '9px 10px', border: 'none', borderRadius: '4px',
  background: 'transparent', color: '#4a2216', cursor: 'pointer', textAlign: 'left',
  fontSize: '10px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase',
}

/* The plan editor header's Help menu: replay the onboarding tour, or end it
   while it's running. */
export default function HelpMenu({ tourRunning, onReplay, onEndTour }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  // A click anywhere else closes it
  useEffect(() => {
    if (!open) return
    const onDown = e => { if (!ref.current?.contains(e.target)) setOpen(false) }
    window.addEventListener('mousedown', onDown)
    return () => window.removeEventListener('mousedown', onDown)
  }, [open])

  const pick = action => () => { setOpen(false); action() }

  return (
    <div ref={ref} data-tour="help" style={{ position: 'relative' }}>
      <Button3D onClick={() => setOpen(o => !o)} aria-expanded={open} aria-haspopup="menu"
        style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
        Help
      </Button3D>
      {open && (
        <div role="menu" style={{
          position: 'absolute', top: 'calc(100% + 8px)', right: 0, zIndex: 30, width: '185px', padding: '6px',
          border: '1px solid #998b7e', borderRadius: '6px', backgroundColor: '#f2ebe3',
          boxShadow: '0 8px 20px rgba(74, 34, 22, 0.18)',
        }}>
          <button type="button" role="menuitem" onClick={pick(onReplay)} style={itemStyle}>
            {tourRunning ? 'Restart tutorial' : 'Replay tutorial'}
          </button>
          {tourRunning && (
            <button type="button" role="menuitem" onClick={pick(onEndTour)} style={itemStyle}>
              End tutorial
            </button>
          )}
        </div>
      )}
    </div>
  )
}
