import { useCallback, useEffect, useState } from 'react'
import LoginPage from '../features/auth/LoginPage'
import ChangePassword from '../features/auth/ChangePassword'
import CaseWorkspace from '../features/cases/CaseWorkspace'
import { api } from '../services/api'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const expired = useCallback(() => {
    setUser(null)
    setNotice('Your session ended. Please sign in again.')
  }, [])

  useEffect(() => {
    let active = true
    api('/api/auth/me').then(data => { if (active) setUser(data.user) })
      .catch(failure => { if (active && failure.status !== 401) setError(failure.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function logout() {
    setBusy(true)
    setError('')
    try {
      const result = await api('/api/auth/logout', { method: 'POST' })
      setUser(null)
      setNotice(result.message)
    } catch (failure) {
      if (failure.status === 401) { setUser(null); setNotice('Your session ended. Sign in again.') }
      else setError(failure.message)
    } finally { setBusy(false) }
  }

  return <>
    <header className="topbar">
      <div className="brand"><span className="brand-mark" aria-hidden="true">S</span><span>Student Support<span className="brand-caption">UNIVERSITY SUPPORT PORTAL</span></span></div>
      {user && <button className="secondary" onClick={logout} disabled={busy}>{busy ? 'Signing out…' : 'Sign out'}</button>}
    </header>
    <main>
      {error && <p className="error" role="alert">{error}</p>}
      {loading ? <p role="status">Checking your session…</p> : !user
        ? <LoginPage notice={notice} onLogin={value => { setUser(value); setError(''); setNotice('') }} />
        : user.must_change_password
          ? <ChangePassword onComplete={message => { setUser(null); setNotice(message) }} />
          : <CaseWorkspace user={user} onExpired={expired} />}
    </main>
    <footer>Student Support Service <span>Private support. Clear next steps.</span></footer>
  </>
}
