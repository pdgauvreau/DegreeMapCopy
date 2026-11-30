import { useState } from 'react'
import { mono } from '../constants/theme'
import AnimatedGrid from '../components/AnimatedGrid'
import Button3D from '../components/Button3D'
import { supabase } from '../lib/supabaseClient'

// Reached from the "reset your password" email: the link signs the student
// in for this one purpose, and they choose a new password here.
export default function ResetPasswordPage({ onDone }) {
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)

  const submit = async e => {
    e.preventDefault()
    setError(null)
    if (password.length < 6) { setError('Use at least 6 characters.'); return }
    if (password !== confirm) { setError('Passwords do not match.'); return }
    setSaving(true)
    const { error: authError } = await supabase.auth.updateUser({ password })
    setSaving(false)
    if (authError) { setError(authError.message); return }
    onDone()
  }

  const input = {
    ...mono, width: '100%', padding: '11px 13px', fontSize: '13px', color: '#3d2215',
    backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '5px', outline: 'none',
  }
  const label = { ...mono, display: 'block', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.14em', color: '#756859', marginBottom: '6px' }

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#f1eeeb', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', position: 'relative' }}>
      <AnimatedGrid />
      <form onSubmit={submit} className="relative z-10" style={{
        width: '100%', maxWidth: '380px', backgroundColor: '#f2ebe3', borderRadius: '6px',
        padding: '28px', boxShadow: '0 16px 48px rgba(58,34,21,0.15)', display: 'flex', flexDirection: 'column', gap: '16px',
      }}>
        <div>
          <h1 className="font-bold" style={{ color: '#3d2215', fontSize: '18px' }}>Set a new password</h1>
          <p className="text-xs" style={{ ...mono, color: '#756859', marginTop: '4px' }}>Then you'll go straight to your plans.</p>
        </div>
        {error && (
          <div className="text-xs leading-relaxed px-3 py-2.5 border-l-2"
            style={{ ...mono, color: '#7f1d1d', borderColor: '#7f1d1d', backgroundColor: '#f6e9e6' }}>
            {error}
          </div>
        )}
        <div>
          <label style={label} htmlFor="new-password">New password</label>
          <input id="new-password" type="password" autoComplete="new-password" autoFocus
            value={password} onChange={e => setPassword(e.target.value)} style={input} />
        </div>
        <div>
          <label style={label} htmlFor="confirm-password">Confirm password</label>
          <input id="confirm-password" type="password" autoComplete="new-password"
            value={confirm} onChange={e => setConfirm(e.target.value)} style={input} />
        </div>
        <Button3D variant="primary" type="submit" disabled={saving} style={{
          padding: '12px 18px', fontSize: '11px', fontWeight: 700, textTransform: 'uppercase',
          letterSpacing: '0.16em', opacity: saving ? 0.6 : 1,
        }}>
          {saving ? 'Saving…' : 'Save password'}
        </Button3D>
      </form>
    </div>
  )
}
