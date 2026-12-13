import PasswordInput from '../../components/PasswordInput'

export default function PasswordResetForm({ busy, onSubmit }) {
  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    if (
      await onSubmit({
        password: data.get('password'),
        admin_password: data.get('admin_password'),
      })
    )
      form.reset()
  }
  return (
    <form onSubmit={submit} className="timeline" aria-busy={busy}>
      <h3>Reset password</h3>
      <p className="small">
        Verify the account holder's identity through your approved process before
        resetting. Existing sessions will end; the user must change the temporary
        password.
      </p>
      <label htmlFor="reset-password">New temporary password</label>
      <PasswordInput
        id="reset-password"
        name="password"
        required
        minLength={15}
        maxLength={128}
        autoComplete="new-password"
        disabled={busy}
      />
      <label htmlFor="reset-admin-password">Your administrator password</label>
      <PasswordInput
        id="reset-admin-password"
        name="admin_password"
        required
        maxLength={128}
        autoComplete="current-password"
        disabled={busy}
      />
      <button disabled={busy}>Reset password</button>
    </form>
  )
}
