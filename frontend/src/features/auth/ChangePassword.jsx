import { useState } from 'react'
import { api } from '../../services/api'
import PasswordInput from '../../components/PasswordInput'

export default function ChangePassword({ onComplete }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    if (data.get('new_password') !== data.get('confirm_password')) {
      setError('The new passwords do not match.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const result = await api('/api/auth/change-password', {
        method: 'POST',
        body: {
          current_password: data.get('current_password'),
          new_password: data.get('new_password'),
        },
      })
      form.reset()
      onComplete(result.message)
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card narrow auth-card">
      <span className="eyebrow">ACCOUNT SECURITY</span>
      <h1>Create your new password</h1>
      <p className="notice">Change your temporary password before continuing.</p>
      <form onSubmit={submit} aria-busy={busy}>
        <label htmlFor="current">Temporary password</label>
        <PasswordInput
          id="current"
          name="current_password"
          autoComplete="current-password"
          required
          maxLength={128}
          disabled={busy}
        />
        <label htmlFor="new">New password</label>
        <PasswordInput
          id="new"
          name="new_password"
          autoComplete="new-password"
          required
          minLength={15}
          maxLength={128}
          disabled={busy}
          aria-describedby="password-help"
        />
        <p id="password-help" className="small">
          Use 15–128 characters. A long, unique passphrase works well.
        </p>
        <label htmlFor="confirm">Confirm new password</label>
        <PasswordInput
          id="confirm"
          name="confirm_password"
          autoComplete="new-password"
          required
          minLength={15}
          maxLength={128}
          disabled={busy}
        />
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <button disabled={busy}>
          {busy ? 'Saving…' : 'Save password and sign out'}
        </button>
      </form>
    </section>
  )
}
