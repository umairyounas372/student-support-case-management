import { useState } from 'react'
import { api } from '../../services/api'
import PasswordInput from '../../components/PasswordInput'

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
        method: 'POST',
        body: { login: fields.get('login'), password: fields.get('password') },
      })
      form.reset()
      onLogin(user)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="auth-page">
      <div className="card auth-card">
        <span className="eyebrow">SIGN IN</span>
        <h2>Welcome back</h2>
        <p className="auth-description">
          Sign in to manage your support requests, conversations and next steps.
        </p>
        {notice && (
          <p className="notice" role="status">
            {notice}
          </p>
        )}
        <form onSubmit={submit} aria-busy={busy}>
          <label htmlFor="login">Username</label>
          <input
            id="login"
            name="login"
            autoComplete="username"
            required
            maxLength={120}
            disabled={busy}
          />
          <label htmlFor="password">Password</label>
          <PasswordInput
            id="password"
            name="password"
            autoComplete="current-password"
            required
            maxLength={128}
            disabled={busy}
          />
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        </form>
        <p className="small">
          Need an account or a password reset? Contact your university support
          administrator.
        </p>
        <p className="auth-disclaimer">
          This service is not monitored for emergencies. For urgent help, use your
          university's emergency channels.
        </p>
      </div>
    </section>
  )
}
