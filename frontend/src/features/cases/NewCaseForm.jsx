import { useState } from 'react'
import { api } from '../../services/api'

export default function NewCaseForm({ categories, onCreated, onCancel, onExpired }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    setBusy(true)
    setError('')
    try {
      const result = await api('/api/cases', {
        method: 'POST',
        body: {
          category: data.get('category'),
          description: data.get('description'),
        },
      })
      form.reset()
      onCreated(result.case)
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="card request-form">
      <h2>How can we help?</h2>
      <p>Share only information relevant to your request.</p>
      <form onSubmit={submit} aria-busy={busy}>
        <label htmlFor="category">Support category</label>
        <select id="category" name="category" required disabled={busy} defaultValue="">
          <option value="" disabled>
            Select a category
          </option>
          {categories.map((category) => (
            <option key={category}>{category}</option>
          ))}
        </select>
        <label htmlFor="description">How can we help?</label>
        <textarea
          id="description"
          name="description"
          rows={6}
          required
          maxLength={5000}
          disabled={busy}
        />
        <p className="small">
          Maximum 5,000 characters. Use synthetic information for this prototype.
        </p>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <div className="actions">
          <button disabled={busy}>{busy ? 'Submitting...' : 'Submit request'}</button>
          <button
            type="button"
            className="secondary"
            onClick={onCancel}
            disabled={busy}
          >
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
