import { useState } from 'react'

export default function DeleteConfirmation({ targetId, label, onConfirm, busy }) {
  const [open, setOpen] = useState(false)
  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    if (
      await onConfirm({
        confirmation: data.get('confirmation'),
        admin_password: data.get('admin_password'),
      })
    ) {
      form.reset()
      setOpen(false)
    }
  }
  if (!open)
    return (
      <button
        type="button"
        className="danger"
        disabled={busy}
        onClick={() => setOpen(true)}
      >
        Delete synthetic {label}
      </button>
    )
  return (
    <form className="delete-confirmation" onSubmit={submit} aria-busy={busy}>
      <h3>Delete synthetic {label}?</h3>
      <p>
        This permanently removes the live record and linked case content. Minimal audit
        history remains. Backups are not erased.
      </p>
      <p className="case-id">Record ID: {targetId}</p>
      <label htmlFor={`confirm-${targetId}`}>Type the complete record ID</label>
      <input
        id={`confirm-${targetId}`}
        name="confirmation"
        required
        autoComplete="off"
        maxLength={36}
        disabled={busy}
      />
      <label htmlFor={`password-${targetId}`}>Your administrator password</label>
      <input
        id={`password-${targetId}`}
        name="admin_password"
        type="password"
        autoComplete="current-password"
        required
        maxLength={128}
        disabled={busy}
      />
      <label className="checkbox-label">
        <input type="checkbox" required disabled={busy} />I confirm this is synthetic
        prototype data.
      </label>
      <div className="actions">
        <button className="danger" disabled={busy}>
          Confirm deletion
        </button>
        <button
          type="button"
          className="secondary"
          disabled={busy}
          onClick={() => setOpen(false)}
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
