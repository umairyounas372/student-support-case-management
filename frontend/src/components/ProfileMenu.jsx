import { useEffect, useRef, useState } from 'react'

export default function ProfileMenu({ user, busy, onLogout }) {
  const [open, setOpen] = useState(false)
  const root = useRef(null)
  const trigger = useRef(null)
  useEffect(() => {
    function outside(event) {
      if (!root.current?.contains(event.target)) setOpen(false)
    }
    function escape(event) {
      if (event.key === 'Escape') {
        setOpen(false)
        trigger.current?.focus()
      }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [])
  return (
    <div
      className="profile-menu"
      ref={root}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false)
      }}
    >
      <button
        ref={trigger}
        className="secondary profile-trigger"
        aria-expanded={open}
        aria-controls="account-profile"
        onClick={() => setOpen((value) => !value)}
      >
        <span className="profile-avatar" aria-hidden="true">
          {user.full_name
            ?.split(' ')
            .filter(Boolean)
            .map((part) => part[0])
            .slice(0, 2)
            .join('')
            .toUpperCase()}
        </span>
        <span>
          <strong>{user.full_name}</strong>
          <span className="profile-role">{user.role_name || user.role}</span>
        </span>
        <span aria-hidden="true">⌄</span>
      </button>
      {open && (
        <section
          id="account-profile"
          className="card profile-panel"
          aria-label="Signed-in profile"
        >
          <h2>Your profile</h2>
          <dl>
            <dt>Name</dt>
            <dd>{user.full_name}</dd>
            <dt>Username</dt>
            <dd>{user.login}</dd>
            <dt>Role</dt>
            <dd>{user.role_name || user.role}</dd>
            <dt>Account scope</dt>
            <dd>{user.role}</dd>
            {user.student_number && (
              <>
                <dt>Student number</dt>
                <dd>{user.student_number}</dd>
              </>
            )}
            {user.course && (
              <>
                <dt>Course</dt>
                <dd>{user.course}</dd>
              </>
            )}
          </dl>
          <button className="secondary" disabled={busy} onClick={onLogout}>
            {busy ? 'Signing out…' : 'Sign out'}
          </button>
        </section>
      )}
    </div>
  )
}
