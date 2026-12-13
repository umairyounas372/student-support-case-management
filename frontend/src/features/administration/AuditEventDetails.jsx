import { useState } from 'react'
import { api } from '../../services/api'

export default function AuditEventDetails({ item, onExpired }) {
  const [details, setDetails] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function show() {
    if (details) {
      setDetails(null)
      return
    }
    setBusy(true)
    setError('')
    try {
      const data = await api(`/api/admin/audit/${item.source}/${item.id}`)
      setDetails(data.details)
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="audit-detail">
      <button
        className="secondary"
        disabled={busy}
        aria-expanded={Boolean(details)}
        onClick={show}
      >
        {busy ? 'Loading...' : details ? 'Hide details' : 'View details'}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {details && (
        <div className="audit-detail-body">
          <p>
            <strong>Performed by:</strong> {details.actor_name}
            {details.actor_role ? ` (${details.actor_role} at the time)` : ''}
          </p>
          {details.status_change && (
            <p>
              <strong>Case status:</strong>{' '}
              {details.status_change.before === details.status_change.after ? (
                `${details.status_change.after} (unchanged)`
              ) : (
                <>
                  {details.status_change.before || 'Not yet created'} &rarr;{' '}
                  {details.status_change.after || 'Record deleted'}
                </>
              )}
            </p>
          )}
          {details.assignment_change && (
            <p>
              <strong>Assigned staff:</strong> {details.assignment_change.before} &rarr;{' '}
              {details.assignment_change.after}
            </p>
          )}
          {details.archive_change && (
            <p>
              <strong>Archive state:</strong>{' '}
              {details.archive_change.before === null
                ? 'Unavailable'
                : details.archive_change.before
                  ? 'Archived'
                  : 'Not archived'}{' '}
              &rarr;{' '}
              {details.archive_change.after === null
                ? 'Record deleted'
                : details.archive_change.after
                  ? 'Archived'
                  : 'Not archived'}
            </p>
          )}
          {details.content !== null && (
            <>
              <strong>{details.content_label}</strong>
              <p className="preserve-text audit-content">{details.content}</p>
            </>
          )}
          {details.explanation && <p className="small">{details.explanation}</p>}
        </div>
      )}
    </div>
  )
}
