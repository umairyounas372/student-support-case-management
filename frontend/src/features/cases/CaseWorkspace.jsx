import { useEffect, useState } from 'react'
import { api } from '../../services/api'
import CaseList from './CaseList'
import CaseDetail from './CaseDetail'
import NewCaseForm from './NewCaseForm'

export default function CaseWorkspace({ user, onExpired }) {
  const [items, setItems] = useState([])
  const [options, setOptions] = useState({ categories: [], transitions: {} })
  const [selected, setSelected] = useState(null)
  const [creating, setCreating] = useState(false)
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [archived, setArchived] = useState(false)
  const [hasMore, setHasMore] = useState(false)
  const [revision, setRevision] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!user.permissions.includes('cases.read')) return
    let active = true
    Promise.all([
      api(
        `/api/cases?page=${page}&status=${encodeURIComponent(status)}&archived=${archived}`,
      ),
      api('/api/cases/options'),
    ])
      .then(([cases, settings]) => {
        if (active) {
          setItems(cases.items)
          setHasMore(cases.has_more)
          setOptions(settings)
        }
      })
      .catch((failure) => {
        if (!active) return
        if (failure.status === 401) onExpired()
        else setError(failure.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [page, status, archived, revision, user.permissions, onExpired])

  function resetView() {
    setSelected(null)
    setCreating(false)
    setPage(1)
    setLoading(true)
    setError('')
    setRevision((value) => value + 1)
  }
  if (!user.permissions.includes('cases.read'))
    return (
      <section className="card">
        <h1>Your account</h1>
        <p>
          Case access is disabled for this account. Contact an administrator to update
          your permissions.
        </p>
      </section>
    )
  const title =
    user.role === 'student'
      ? 'My support requests'
      : user.role === 'staff'
        ? 'Assigned cases'
        : 'Support cases'
  return (
    <section className="case-workspace">
      <div className="workspace-heading">
        <div>
          <h1>{title}</h1>
          <p>
            {user.role === 'student'
              ? 'Your requests and updates, all in one place.'
              : user.role === 'staff'
                ? 'Conversations and next steps for your assigned cases.'
                : 'Review requests and connect students with the right support.'}
          </p>
        </div>
        {!selected && !creating && user.permissions.includes('cases.create') && (
          <button
            onClick={() => {
              setCreating(true)
              setSelected(null)
            }}
          >
            New request
          </button>
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {selected || creating ? (
        <div className="focused-workspace">
          <button
            className="back-link"
            onClick={() => {
              setSelected(null)
              setCreating(false)
              setError('')
            }}
          >
            &larr; {title}
          </button>
          {creating ? (
            <NewCaseForm
              categories={options.categories}
              onExpired={onExpired}
              onCancel={() => setCreating(false)}
              onCreated={(record) => {
                setCreating(false)
                setSelected(record.id)
                setRevision((value) => value + 1)
              }}
            />
          ) : (
            <CaseDetail
              key={selected}
              caseId={selected}
              user={user}
              transitions={options.transitions}
              deletionEnabled={options.deletion_enabled}
              onExpired={onExpired}
              onChanged={() => setRevision((value) => value + 1)}
              onDeleted={() => {
                setSelected(null)
                setRevision((value) => value + 1)
              }}
            />
          )}
        </div>
      ) : (
        <>
          <div className="request-tabs" aria-label="Case status filters">
            {['', ...Object.keys(options.transitions)].map((value) => (
              <button
                key={value || 'all'}
                className={status === value ? 'tab-current' : ''}
                aria-pressed={status === value}
                onClick={() => {
                  resetView()
                  setStatus(value)
                }}
              >
                {value || 'All requests'}
              </button>
            ))}
          </div>
          <div className="list-tools">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={archived}
                onChange={(event) => {
                  resetView()
                  setArchived(event.target.checked)
                }}
              />
              Show archived cases
            </label>
            <button
              className="text-button"
              onClick={() => {
                setLoading(true)
                setError('')
                setRevision((value) => value + 1)
              }}
            >
              Refresh list
            </button>
          </div>
          {loading ? (
            <p role="status" className="empty">
              Loading cases...
            </p>
          ) : (
            <CaseList
              items={items}
              selectedId={selected}
              onSelect={(id) => {
                setCreating(false)
                setSelected(id)
              }}
            />
          )}
          <div className="pagination">
            <button
              className="secondary"
              disabled={page === 1 || loading}
              onClick={() => {
                setLoading(true)
                setPage((value) => value - 1)
              }}
            >
              Previous
            </button>
            <span>Page {page}</span>
            <button
              className="secondary"
              disabled={!hasMore || loading}
              onClick={() => {
                setLoading(true)
                setPage((value) => value + 1)
              }}
            >
              Next
            </button>
          </div>
        </>
      )}
      <p className="prototype-note">
        Use synthetic information for this prototype. This service is not monitored for
        emergencies.
      </p>
    </section>
  )
}
