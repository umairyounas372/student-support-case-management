import { useState } from 'react'
import PasswordInput from '../../components/PasswordInput'

export default function AccountForm({ account, busy, onSubmit }) {
  const [role, setRole] = useState(account?.role || 'student')
  async function submit(event) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const body = {
      full_name: data.get('full_name'),
      role,
      student_number: role === 'student' ? data.get('student_number') : null,
      course: role === 'student' ? data.get('course') : null,
    }
    if (account)
      Object.assign(body, {
        version: account.version,
        is_active: data.get('is_active') === 'on',
      })
    else
      Object.assign(body, { login: data.get('login'), password: data.get('password') })
    await onSubmit(body)
  }
  return (
    <form onSubmit={submit} aria-busy={busy}>
      {!account && (
        <>
          <label htmlFor="account-login">Username</label>
          <input
            id="account-login"
            name="login"
            required
            minLength={3}
            maxLength={120}
            autoComplete="off"
            disabled={busy}
          />
        </>
      )}
      <label htmlFor="account-name">Full name</label>
      <input
        id="account-name"
        name="full_name"
        defaultValue={account?.full_name || ''}
        required
        maxLength={120}
        disabled={busy}
      />
      <label htmlFor="account-role">Role</label>
      <select
        id="account-role"
        value={role}
        onChange={(event) => setRole(event.target.value)}
        disabled={busy}
      >
        <option value="student">Student</option>
        <option value="staff">Support staff</option>
        <option value="admin">Administrator</option>
      </select>
      {role === 'student' && (
        <>
          <label htmlFor="student-number">Student number</label>
          <input
            id="student-number"
            name="student_number"
            defaultValue={account?.student_number || ''}
            required
            maxLength={40}
            disabled={busy}
          />
          <label htmlFor="account-course">Course</label>
          <input
            id="account-course"
            name="course"
            defaultValue={account?.course || ''}
            required
            maxLength={120}
            disabled={busy}
          />
        </>
      )}
      {account ? (
        <label className="checkbox-label">
          <input
            type="checkbox"
            name="is_active"
            defaultChecked={account.is_active}
            disabled={busy}
          />
          Account active
        </label>
      ) : (
        <>
          <label htmlFor="temporary-password">Temporary password</label>
          <PasswordInput
            id="temporary-password"
            name="password"
            required
            minLength={15}
            maxLength={128}
            autoComplete="new-password"
            disabled={busy}
          />
          <p className="small">
            15-128 characters. The user must replace this password on first sign-in.
            Share it through an approved private channel.
          </p>
        </>
      )}
      <button disabled={busy}>
        {busy ? 'Saving...' : account ? 'Save account changes' : 'Create account'}
      </button>
    </form>
  )
}
