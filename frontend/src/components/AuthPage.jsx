import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { BloomMark } from './common/BotanicalArt.jsx'
import { api, setCsrfToken } from '../services/api.js'

export function AuthPage({ onAuthenticated }) {
  const [registering, setRegistering] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(true)
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault(); setError(''); setBusy(true)
    const passwordLength = Array.from(password).length
    if (passwordLength < 12 || passwordLength > 128) {
      setError('Password must be between 12 and 128 characters.')
      setBusy(false)
      return
    }
    try {
      const result = await api(`/auth/${registering ? 'register' : 'login'}`, {
        method: 'POST',
        body: JSON.stringify({ email, password, remember_me: registering || rememberMe }),
      })
      setCsrfToken(result.csrf_token); onAuthenticated(result.user)
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <main className="auth-page"><section className="auth-card">
    <div className="auth-brand"><BloomMark size={30} /><span>bloom<strong>clock</strong></span></div>
    <p className="workspace-label">YOUR PRIVATE FLOWER WORKSPACE</p>
    <h1>{registering ? 'Create your account' : 'Welcome back'}</h1>
    <p className="auth-copy">Keep your batches, observations, and event plans in your own workspace.</p>
    <form onSubmit={submit}>
      <label className="auth-field">Email address<input type="email" autoComplete="email" required maxLength={254} value={email} onChange={e => setEmail(e.target.value)} /></label>
      <div className="auth-field">
        <label htmlFor="auth-password">Password</label>
        <div className="auth-password-control">
          <input id="auth-password" type={passwordVisible ? 'text' : 'password'} autoComplete={registering ? 'new-password' : 'current-password'} aria-describedby="auth-password-requirement" required value={password} onChange={e => setPassword(e.target.value)} />
          <button className="auth-password-toggle" type="button" aria-label={passwordVisible ? 'Hide password' : 'Show password'} aria-pressed={passwordVisible} onClick={() => setPasswordVisible(value => !value)}>
            {passwordVisible ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
          </button>
        </div>
        <small id="auth-password-requirement">Password must be 12-128 characters.</small>
      </div>
      {!registering && <label className="auth-remember">
        <input type="checkbox" checked={rememberMe} onChange={event => setRememberMe(event.target.checked)} />
        <span>Keep me logged in</span>
      </label>}
      {error && <p className="auth-error" role="alert">{error}</p>}
      <button className="button button-primary auth-submit" disabled={busy}>{busy ? 'Please wait…' : registering ? 'Create account' : 'Log in'}</button>
    </form>
    <button className="auth-switch" onClick={() => { setError(''); setRegistering(v => !v) }}>{registering ? 'Already have an account? Log in' : 'New to BloomClock? Create an account'}</button>
  </section></main>
}
