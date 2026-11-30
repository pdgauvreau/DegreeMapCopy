import { useState } from 'react'
import { mono } from '../constants/theme'
import AnimatedGrid from '../components/AnimatedGrid'
import Button3D from '../components/Button3D'
import { supabase } from '../lib/supabaseClient'

export default function LoginPage({ onLogin }) {
  const [tab, setTab] = useState('login')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [form, setForm] = useState({ email: '', password: '', confirm: '' })
  const [focusedField, setFocusedField] = useState(null)
  const [forgotHovered, setForgotHovered] = useState(false)
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [confirmationSent, setConfirmationSent] = useState(false)
  const [resetSent, setResetSent] = useState(false)

  // "Forgot password?": email a reset link to the address in the Email field
  const sendReset = async () => {
    setError(null)
    setResetSent(false)
    if (!form.email.trim()) {
      setError('Enter your email below, then click "Forgot password?" again.')
      return
    }
    const { error: authError } = await supabase.auth.resetPasswordForEmail(form.email.trim(), {
      redirectTo: window.location.origin,
    })
    if (authError) setError(authError.message)
    else setResetSent(true)
  }

  const handleChange = e => setForm({ ...form, [e.target.name]: e.target.value })

  const handleSubmit = async e => {
    e.preventDefault()
    setError(null)
    setConfirmationSent(false)

    if (tab === 'signup' && form.password !== form.confirm) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    const { data, error: authError } =
      tab === 'login'
        ? await supabase.auth.signInWithPassword({ email: form.email, password: form.password })
        : await supabase.auth.signUp({ email: form.email, password: form.password })
    setSubmitting(false)

    if (authError) {
      setError(authError.message)
      return
    }

    if (tab === 'signup' && !data.session) {
      // Email confirmation is required before a session is issued.
      setConfirmationSent(true)
      return
    }

    onLogin?.()
  }

  const inputStyle = field => ({
    ...mono,
    width: '100%',
    padding: '11px 13px',
    fontSize: '13px',
    color: '#3d2215',
    backgroundColor: '#f8f4f0',
    border: `1px solid ${focusedField === field ? '#7f1d1d' : '#bfb2a5'}`,
    borderRadius: '5px',
    outline: 'none',
    boxSizing: 'border-box',
    transition: 'border-color 0.15s',
  })

  const labelStyle = {
    ...mono,
    display: 'block',
    fontSize: '10px',
    fontWeight: 700,
    textTransform: 'uppercase',
    letterSpacing: '0.16em',
    color: '#756859',
    marginBottom: '6px',
  }

  const EyeIcon = ({ visible }) => visible ? (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94" />
      <path d="M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19" />
      <line x1="1" y1="1" x2="23" y2="23" />
    </svg>
  ) : (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  )

  return (
    <div className="min-h-screen flex items-center justify-center" style={{ backgroundColor: '#f1eeeb' }}>
      <AnimatedGrid speed="3s" opacity={0.055} />

      <div className="relative z-10 w-full max-w-[860px] mx-6 flex flex-wrap items-center gap-[10px]">

        {/* ── Left — branding, floating on the page background ── */}
        <div className="py-4" style={{ flex: '1 1 240px' }}>
          <p className="text-[15px] tracking-[0.2em] uppercase mb-4" style={{ ...mono, color: '#756859' }}>
            School of Computing
          </p>
          <h1 className="text-[56px] font-bold uppercase leading-[0.95] tracking-tight" style={{ ...mono, color: '#4a2216' }}>
            Degree<br /><span style={{ color: '#7f1d1d' }}>Map</span>
          </h1>

          <div className="mt-10">
            <p className="text-[15px] uppercase tracking-[0.16em]" style={{ ...mono, color: '#998b7e' }}>
              University of Utah
            </p>
            <p className="mt-1.5 text-[12px] tracking-[0.1em]" style={{ ...mono, color: '#dfd6cc' }}>
              40.7649° N &nbsp;·&nbsp; 111.8421° W
            </p>
          </div>
        </div>

        {/* ── Right — white form card ─────────────────────────── */}
        <div
          className="relative px-9 py-7"
          style={{
            flex: '1.3 1 340px',
            backgroundColor: '#faf8f5',
            border: '1px solid #e4dcd2',
            borderRadius: '10px',
            boxShadow: '0 1px 0 rgba(40,20,10,0.06), 0 32px 64px -16px rgba(40,20,10,0.22)',
          }}
        >
          <span className="plot-corner plot-corner--tl" />
          <span className="plot-corner plot-corner--tr" />
          <span className="plot-corner plot-corner--bl" />
          <span className="plot-corner plot-corner--br" />

        {/* Tab switcher */}
        <div className="flex border-b mb-5" style={{ borderColor: '#dfd6cc' }}>
          {['login', 'signup'].map(t => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className="flex-1 pb-2 text-xs font-semibold uppercase tracking-[0.15em] transition-colors"
              style={{
                ...mono,
                color: tab === t ? '#4a2216' : '#756859',
                marginBottom: '-1px',
                background: 'none',
                border: 'none',
                borderBottom: tab === t ? '2px solid #7f1d1d' : '2px solid transparent',
                cursor: 'pointer',
              }}
            >
              {t === 'login' ? 'Log In' : 'Sign Up'}
            </button>
          ))}
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-3.5">

          {tab === 'signup' && (
            <div className="text-xs leading-relaxed px-3 py-2.5 border-l-2"
              style={{ ...mono, color: '#756859', borderColor: '#7f1d1d', backgroundColor: '#ede8e3' }}>
              Use your <span style={{ color: '#4a2216', fontWeight: 700 }}>@utah.edu</span> email to register.
            </div>
          )}

          {error && (
            <div className="text-xs leading-relaxed px-3 py-2.5 border-l-2"
              style={{ ...mono, color: '#7f1d1d', borderColor: '#7f1d1d', backgroundColor: '#f6e9e6' }}>
              {error}
            </div>
          )}

          {resetSent && (
            <div className="text-xs leading-relaxed px-3 py-2.5 border-l-2"
              style={{ ...mono, color: '#3d6b3d', borderColor: '#3d6b3d', backgroundColor: '#eaf3ea' }}>
              If an account exists for that email, a link to reset your password is on its way.
              It can take a few minutes, so check your spam folder too.
            </div>
          )}

          {confirmationSent && (
            <div className="text-xs leading-relaxed px-3 py-2.5 border-l-2"
              style={{ ...mono, color: '#3d6b3d', borderColor: '#3d6b3d', backgroundColor: '#eaf3ea' }}>
              Check your email to confirm your account before logging in.
            </div>
          )}

          {/* Email */}
          <div>
            <label style={labelStyle}>Email</label>
            <input
              type="email"
              name="email"
              value={form.email}
              onChange={handleChange}
              placeholder="you@utah.edu"
              required
              onFocus={() => setFocusedField('email')}
              onBlur={() => setFocusedField(null)}
              style={inputStyle('email')}
            />
          </div>

          {/* Password */}
          <div>
            <label style={labelStyle}>Password</label>
            <div className="relative">
              <input
                type={showPassword ? 'text' : 'password'}
                name="password"
                value={form.password}
                onChange={handleChange}
                placeholder="••••••••"
                required
                onFocus={() => setFocusedField('password')}
                onBlur={() => setFocusedField(null)}
                style={{ ...inputStyle('password'), paddingRight: '36px' }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2"
                style={{ color: '#998b7e', background: 'none', border: 'none', cursor: 'pointer' }}
              >
                <EyeIcon visible={showPassword} />
              </button>
            </div>
          </div>

          {/* Confirm Password */}
          {tab === 'signup' && (
            <div>
              <label style={labelStyle}>Confirm Password</label>
              <div className="relative">
                <input
                  type={showConfirm ? 'text' : 'password'}
                  name="confirm"
                  value={form.confirm}
                  onChange={handleChange}
                  placeholder="••••••••"
                  required
                  onFocus={() => setFocusedField('confirm')}
                  onBlur={() => setFocusedField(null)}
                  style={{ ...inputStyle('confirm'), paddingRight: '36px' }}
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm(!showConfirm)}
                  className="absolute right-3 top-1/2 -translate-y-1/2"
                  style={{ color: '#998b7e', background: 'none', border: 'none', cursor: 'pointer' }}
                >
                  <EyeIcon visible={showConfirm} />
                </button>
              </div>
            </div>
          )}

          {/* Forgot password */}
          {tab === 'login' && (
            <div className="flex justify-end -mt-1">
              <button
                type="button"
                onClick={sendReset}
                onMouseEnter={() => setForgotHovered(true)}
                onMouseLeave={() => setForgotHovered(false)}
                className="text-xs uppercase tracking-[0.12em] transition-colors"
                style={{ ...mono, color: forgotHovered ? '#7f1d1d' : '#998b7e', background: 'none', border: 'none', cursor: 'pointer' }}
              >
                Forgot password?
              </button>
            </div>
          )}

          {/* Submit */}
          <div className="pt-1 flex gap-2.5">
            <Button3D
              variant="primary"
              type="submit"
              disabled={submitting}
              className="flex-1"
              style={{
                padding: '12px 18px',
                fontSize: '11px',
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '0.16em',
                opacity: submitting ? 0.6 : 1,
              }}
            >
              {submitting ? 'Working…' : `→ ${tab === 'login' ? 'Log In' : 'Create Account'}`}
            </Button3D>

            <Button3D
              variant="pill"
              type="button"
              className="flex-1"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px',
                padding: '12px 12px',
                fontSize: '10px',
                letterSpacing: '0.06em',
                whiteSpace: 'nowrap',
              }}
            >
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" style={{ flexShrink: 0 }}>
                <rect x="3" y="11" width="18" height="11" rx="0" ry="0" />
                <path d="M7 11V7a5 5 0 0110 0v4" />
              </svg>
              University SSO
            </Button3D>
          </div>

          {/* Switch tab */}
          <p className="text-xs pt-1" style={{ ...mono, color: '#998b7e' }}>
            {tab === 'login' ? 'No account? ' : 'Have an account? '}
            <button
              type="button"
              onClick={() => setTab(tab === 'login' ? 'signup' : 'login')}
              style={{ color: '#7f1d1d', background: 'none', border: 'none', cursor: 'pointer', fontWeight: 700, textDecoration: 'underline', textUnderlineOffset: '3px' }}
            >
              {tab === 'login' ? 'Sign up' : 'Log in'}
            </button>
          </p>
        </form>
        </div>

      </div>
    </div>
  )
}
