import { useState } from 'react'
import { api } from '../../services/api'

export default function LoginPage({ onLogin, notice }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const fields = new FormData(form)
    setBusy(true)
    setError('')
    try {
      const { user } = await api('/api/auth/login', {
        method: 'POST', body: { login: fields.get('login'), password: fields.get('password') },
      })
      form.reset()
      onLogin(user)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="login-grid">
    <div className="intro">
      <span className="eyebrow">STUDENT SUPPORT SERVICE</span>
      <h1>A place to ask.<br />A way forward.</h1>
      <p>Access your university support account to ask for help and stay connected with your support team.</p>
      <div className="support-tags"><span>Academic</span><span>Wellbeing</span><span>Financial</span><span>Disability</span><span>Accommodation</span></div>
      <p className="small">This service is not monitored for emergencies. For urgent help, use your university’s emergency channels.</p>
    </div>
    <div className="card">
      <span className="eyebrow">YOUR SUPPORT ACCOUNT</span>
      <h2>Welcome back</h2>
      <p>Sign in using your assigned username.</p>
      {notice && <p className="notice" role="status">{notice}</p>}
      <form onSubmit={submit} aria-busy={busy}>
        <label htmlFor="login">Username</label>
        <input id="login" name="login" autoComplete="username" required maxLength={120} disabled={busy} />
        <label htmlFor="password">Password</label>
        <input id="password" name="password" type="password" autoComplete="current-password" required maxLength={128} disabled={busy} />
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
      <p className="small">Need an account or a password reset? Contact your university support administrator.</p>
    </div>
  </section>
}
