import { useEffect, useState } from 'react'
import { api } from '../../services/api'
import AuditEventDetails from './AuditEventDetails'

export default function AuditPage({ onExpired }) {
  const [source, setSource] = useState('all')
  const [outcome, setOutcome] = useState('')
  const [action, setAction] = useState('')
  const [page, setPage] = useState(1)
  const [revision, setRevision] = useState(0)
  const [items, setItems] = useState([])
  const [more, setMore] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let active = true
    api(
      `/api/admin/audit?page=${page}&source=${source}&outcome=${outcome}&action=${encodeURIComponent(action)}`,
    )
      .then((data) => {
        if (active) {
          setItems(data.items)
          setMore(data.has_more)
        }
      })
      .catch((failure) => {
        if (active) {
          if (failure.status === 401) onExpired()
          else setError(failure.message)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [source, outcome, action, page, revision, onExpired])
  function filter(event) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setSource(data.get('source'))
    setOutcome(data.get('outcome'))
    setAction(data.get('action').trim())
    setPage(1)
    setError('')
    setLoading(true)
    setRevision((value) => value + 1)
  }
  return (
    <section>
      <h1>Audit activity</h1>
      <p>
        Review who changed what and when. Open an event to see its recorded details.
      </p>
      <form className="card audit-filters" onSubmit={filter}>
        <div>
          <label htmlFor="audit-source">Source</label>
          <select id="audit-source" name="source">
            <option value="all">All stores</option>
            <option value="identity">Identity</option>
            <option value="cases">Cases</option>
          </select>
        </div>
        <div>
          <label htmlFor="audit-outcome">Operation result</label>
          <select id="audit-outcome" name="outcome">
            <option value="">All results</option>
            <option value="success">Success</option>
            <option value="denied">Denied</option>
          </select>
        </div>
        <div>
          <label htmlFor="audit-action">Exact action (optional)</label>
          <input
            id="audit-action"
            name="action"
            maxLength={60}
            placeholder="case_archived"
            pattern="[a-z_]*"
          />
        </div>
        <button>Apply filters</button>
      </form>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="card audit-table">
        {loading ? (
          <p role="status">Loading audit events...</p>
        ) : (
          <table>
            <caption>Audit events, newest first</caption>
            <thead>
              <tr>
                <th>Time</th>
                <th>Action</th>
                <th>Account reference</th>
                <th>Record reference</th>
                <th>Result</th>
                <th>Details and case changes</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={`${item.source}-${item.id}`}>
                  <td>
                    <time dateTime={item.occurred_at}>
                      {new Date(item.occurred_at).toLocaleString()}
                    </time>
                  </td>
                  <td>
                    <strong>{item.action.replaceAll('_', ' ')}</strong>
                    <span className="muted-block">{item.source}</span>
                  </td>
                  <td className="case-id">
                    {item.actor_id || 'Local operator / unknown'}
                  </td>
                  <td className="case-id">{item.target_id || '-'}</td>
                  <td>
                    <span
                      className={`badge ${item.outcome === 'success' ? 'status-active' : 'status-inactive'}`}
                    >
                      {item.outcome}
                    </span>
                  </td>
                  <td>
                    <AuditEventDetails item={item} onExpired={onExpired} />
                  </td>
                </tr>
              ))}
              {!items.length && (
                <tr>
                  <td colSpan={6}>No events match the filters.</td>
                </tr>
              )}
            </tbody>
          </table>
        )}
        <div className="pagination">
          <button
            className="secondary"
            disabled={page === 1}
            onClick={() => setPage((value) => value - 1)}
          >
            Previous
          </button>
          <span>Page {page}</span>
          <button
            className="secondary"
            disabled={!more || page >= 100}
            onClick={() => setPage((value) => value + 1)}
          >
            Next
          </button>
        </div>
      </div>
      <p className="small">
        Browsing audit activity is itself logged. Events are not editable through this
        application. Local database files remain alterable by a privileged host
        operator.
      </p>
    </section>
  )
}
