import { useEffect } from 'react'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

// Shown when a course that's already in the plan is added to another
// semester. A course can only be planned once, so the choice is to move it.
export default function AlreadyPlannedModal({ course, fromLabel, toLabel, onMove, onClose }) {
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0,
        backgroundColor: 'rgba(58, 34, 21, 0.45)',
        zIndex: 1100,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '24px',
      }}
    >
      <div
        role="dialog"
        aria-labelledby="already-planned-title"
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '6px',
          width: '100%',
          maxWidth: '400px',
          boxShadow: '0 16px 48px rgba(58,34,21,0.22)',
          overflow: 'hidden',
        }}
      >
        <div style={{ padding: '20px 24px', borderBottom: '1px solid #e0d6cc' }}>
          <h2 id="already-planned-title" className="font-bold" style={{ color: '#3d2215', fontSize: '15px', lineHeight: '1.3' }}>
            Already in your plan
          </h2>
          <p className="text-xs" style={{ ...mono, color: '#756859', marginTop: '2px' }}>{course.code}</p>
        </div>

        <div style={{ padding: '20px 24px 24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <p className="text-sm" style={{ color: '#5a3a2a', lineHeight: '1.6' }}>
            {course.code} is planned in <strong>{fromLabel}</strong>. A course can only be in your
            plan once — move it to <strong>{toLabel}</strong> instead?
          </p>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
            <Button3D onClick={onClose} style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
              Cancel
            </Button3D>
            <Button3D variant="primary" onClick={onMove} autoFocus
              style={{ padding: '6px 16px', fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
              Add here instead
            </Button3D>
          </div>
        </div>
      </div>
    </div>
  )
}
