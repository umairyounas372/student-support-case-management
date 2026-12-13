import { useState } from 'react'

export default function Timeline({
  title,
  items,
  page,
  hasMore,
  onPage,
  onSubmit,
  disabled,
  busy,
  internal = false,
}) {
  const [body, setBody] = useState('')
  async function submit(event) {
    event.preventDefault()
    if (await onSubmit(body)) setBody('')
  }
  const fieldId = internal ? 'internal-note' : 'public-message'
  return (
    <section className={internal ? 'timeline internal' : 'timeline'}>
      <h3>{title}</h3>
      {internal && (
        <p className="small">Staff only. Students cannot access these notes.</p>
      )}
      {!items.length && <p className="small">No entries yet.</p>}
      {items.map((item) => (
        <article className="entry" key={item.id}>
          <div className="entry-meta">
            <strong>{item.author}</strong>
            <time dateTime={item.created_at}>
              {new Date(item.created_at).toLocaleString()}
            </time>
          </div>
          <p className="preserve-text">{item.body}</p>
        </article>
      ))}
      {(page > 1 || hasMore) && (
        <div className="pagination">
          <button
            className="secondary"
            disabled={page === 1 || busy}
            onClick={() => onPage(page - 1)}
          >
            Previous
          </button>
          <span>Page {page}</span>
          <button
            className="secondary"
            disabled={!hasMore || busy}
            onClick={() => onPage(page + 1)}
          >
            Next
          </button>
        </div>
      )}
      {!disabled && (
        <form onSubmit={submit} aria-busy={busy}>
          <label htmlFor={fieldId}>
            {internal ? 'Add an internal note' : 'Add a message'}
          </label>
          <textarea
            id={fieldId}
            value={body}
            onChange={(event) => setBody(event.target.value)}
            required
            maxLength={5000}
            rows={3}
            disabled={busy}
          />
          <button disabled={busy}>
            {busy ? 'Saving...' : internal ? 'Save private note' : 'Send message'}
          </button>
        </form>
      )}
    </section>
  )
}
