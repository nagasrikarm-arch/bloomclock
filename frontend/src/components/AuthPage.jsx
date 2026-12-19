import { useState } from 'react'
import { BloomMark } from './common/BotanicalArt.jsx'
import { api, setCsrfToken } from '../services/api.js'

export function AuthPage({ onAuthenticated }) {
  const [registering, setRegistering] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault(); setError(''); setBusy(true)
    try {
      const result = await api(`/auth/${registering ? 'register' : 'login'}`, { method: 'POST', body: JSON.stringify({ email, password }) })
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
      <label className="auth-field">Password<input type="password" autoComplete={registering ? 'new-password' : 'current-password'} required minLength={12} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} /><small>Use at least 12 characters.</small></label>
      {error && <p className="auth-error" role="alert">{error}</p>}
      <button className="button button-primary auth-submit" disabled={busy}>{busy ? 'Please wait…' : registering ? 'Create account' : 'Log in'}</button>
    </form>
    <button className="auth-switch" onClick={() => { setError(''); setRegistering(v => !v) }}>{registering ? 'Already have an account? Log in' : 'New to BloomClock? Create an account'}</button>
  </section></main>
}
