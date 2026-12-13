import { useCallback, useEffect, useState } from 'react'
import LoginPage from '../features/auth/LoginPage'
import ChangePassword from '../features/auth/ChangePassword'
import CaseWorkspace from '../features/cases/CaseWorkspace'
import { api } from '../services/api'
import AccountsPage from '../features/administration/AccountsPage'
import AuditPage from '../features/administration/AuditPage'
import SettingsPage from '../features/administration/SettingsPage'
import ProfileMenu from '../components/ProfileMenu'
import universityLogo from '../assets/university-logo.webp?no-inline'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [section, setSection] = useState('cases')
  const expired = useCallback(() => {
    setUser(null)
    setSection('cases')
    setNotice('Your session ended. Please sign in again.')
  }, [])

  useEffect(() => {
    let active = true
    api('/api/auth/me')
      .then((data) => {
        if (active) setUser(data.user)
      })
      .catch((failure) => {
        if (active && failure.status !== 401) setError(failure.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function logout() {
    setBusy(true)
    setError('')
    try {
      const result = await api('/api/auth/logout', { method: 'POST' })
      setUser(null)
      setSection('cases')
      setNotice(result.message)
    } catch (failure) {
      if (failure.status === 401) {
        setUser(null)
        setNotice('Your session ended. Sign in again.')
      } else setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <header className="topbar">
        <a
          className="brand"
          href="#main-content"
          aria-label="Leeds Trinity University Student Support Case Management System"
        >
          <img
            className="university-logo"
            src={universityLogo}
            alt="Leeds Trinity University"
          />
          <span className="brand-name">Student Support Case Management System</span>
        </a>
        {user?.role === 'admin' && !user.must_change_password && (
          <nav className="section-nav" aria-label="Administrator workspace">
            {[
              ['cases', 'Cases'],
              ['accounts', 'Accounts'],
              ['audit', 'Audit activity'],
              ['settings', 'Settings'],
            ].map(([value, label]) => (
              <button
                key={value}
                className={section === value ? 'nav-current' : ''}
                aria-current={section === value ? 'page' : undefined}
                onClick={() => setSection(value)}
              >
                {label}
              </button>
            ))}
          </nav>
        )}
        {user && (
          <ProfileMenu key={user.id} user={user} busy={busy} onLogout={logout} />
        )}
      </header>
      <main id="main-content" tabIndex={-1}>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {loading ? (
          <p role="status">Checking your session…</p>
        ) : !user ? (
          <LoginPage
            notice={notice}
            onLogin={(value) => {
              setUser(value)
              setError('')
              setNotice('')
            }}
          />
        ) : user.must_change_password ? (
          <ChangePassword
            onComplete={(message) => {
              setUser(null)
              setNotice(message)
            }}
          />
        ) : user.role === 'admin' && section === 'accounts' ? (
          <AccountsPage onExpired={expired} />
        ) : user.role === 'admin' && section === 'audit' ? (
          <AuditPage onExpired={expired} />
        ) : user.role === 'admin' && section === 'settings' ? (
          <SettingsPage onExpired={expired} />
        ) : (
          <CaseWorkspace user={user} onExpired={expired} />
        )}
      </main>
      <footer>
        Student Support Case Management System{' '}
        <span>Private support. Clear next steps.</span>
      </footer>
    </>
  )
}
