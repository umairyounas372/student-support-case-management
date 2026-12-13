import { useEffect, useState } from 'react'
import { api } from '../../services/api'
import Timeline from './Timeline'
import CaseLifecycle from './CaseLifecycle'

export default function CaseDetail({
  caseId,
  user,
  transitions,
  deletionEnabled,
  onChanged,
  onDeleted,
  onExpired,
}) {
  const [record, setRecord] = useState(null)
  const [activeTab, setActiveTab] = useState('conversation')
  const [messages, setMessages] = useState({ items: [] })
  const [notes, setNotes] = useState({ items: [] })
  const [staff, setStaff] = useState([])
  const [staffMore, setStaffMore] = useState(false)
  const [staffPage, setStaffPage] = useState(1)
  const [messagePage, setMessagePage] = useState(1)
  const [notePage, setNotePage] = useState(1)
  const [revision, setRevision] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    const paths = [
      `/api/cases/${caseId}`,
      `/api/cases/${caseId}/messages?page=${messagePage}`,
    ]
    if (user.permissions.includes('notes.read'))
      paths.push(`/api/cases/${caseId}/notes?page=${notePage}`)
    Promise.all(paths.map((path) => api(path)))
      .then(([detail, publicMessages, privateNotes]) => {
        if (!active) return
        setRecord(detail.case)
        setMessages(publicMessages)
        setNotes(privateNotes || { items: [] })
      })
      .catch((failure) => {
        if (!active) return
        setRecord(null)
        if (failure.status === 401) onExpired()
        else setError(failure.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [caseId, messagePage, notePage, revision, user.role, user.permissions, onExpired])

  useEffect(() => {
    if (user.role !== 'admin') return
    let active = true
    api(`/api/cases/staff?page=${staffPage}`)
      .then((data) => {
        if (active) {
          setStaff(data.items)
          setStaffMore(data.has_more)
        }
      })
      .catch((failure) => {
        if (active) setError(failure.message)
      })
    return () => {
      active = false
    }
  }, [user.role, staffPage])

  async function mutate(suffix, body) {
    setBusy(true)
    setError('')
    try {
      const data = await api(`/api/cases/${caseId}/${suffix}`, {
        method: 'POST',
        body: { ...body, version: record.version },
      })
      if (suffix === 'delete') {
        onDeleted()
        return true
      }
      setRecord(data.case)
      setRevision((value) => value + 1)
      onChanged()
      return true
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
      return false
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <p role="status">Loading case...</p>
  if (!record)
    return (
      <p className="error" role="alert">
        {error || 'Case unavailable.'}
      </p>
    )
  return (
    <section className="card case-detail" aria-label="Case details">
      <div className="case-heading">
        <span className="eyebrow">{record.category}</span>
        <span className="badge" data-status={record.status}>
          {record.status}
        </span>
      </div>
      <h2>Support request</h2>
      <p className="case-id">{record.id}</p>
      <p className="small">
        {record.student_name && `Student: ${record.student_name} | `}Assigned:{' '}
        {record.assigned_staff_name || 'Not yet assigned'}
      </p>
      <p className="preserve-text description">{record.description}</p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button
        className="secondary"
        disabled={busy}
        onClick={() => {
          setError('')
          setRevision((value) => value + 1)
        }}
      >
        Reload case
      </button>
      {record.archived && (
        <p className="notice">This case is archived and read-only.</p>
      )}
      {!record.archived && user.permissions.includes('cases.status') && (
        <div className="case-controls">
          {user.role === 'admin' && (
            <form
              onSubmit={(event) => {
                event.preventDefault()
                mutate('assignment', {
                  staff_id: new FormData(event.currentTarget).get('staff_id'),
                })
              }}
            >
              <label htmlFor="assignee">Assign a support staff member</label>
              <select
                key={`${staffPage}-${record.assigned_staff_id}`}
                id="assignee"
                name="staff_id"
                required
                disabled={busy}
                defaultValue={
                  staff.some((item) => item.id === record.assigned_staff_id)
                    ? record.assigned_staff_id
                    : ''
                }
              >
                <option value="" disabled>
                  Select active staff
                </option>
                {staff.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.full_name}
                  </option>
                ))}
              </select>
              <button disabled={busy || !staff.length}>Save assignment</button>
              {(staffPage > 1 || staffMore) && (
                <div className="pagination">
                  <button
                    type="button"
                    className="secondary"
                    disabled={staffPage === 1}
                    onClick={() => setStaffPage((value) => value - 1)}
                  >
                    Previous staff
                  </button>
                  <button
                    type="button"
                    className="secondary"
                    disabled={!staffMore}
                    onClick={() => setStaffPage((value) => value + 1)}
                  >
                    More staff
                  </button>
                </div>
              )}
            </form>
          )}
          <form
            onSubmit={(event) => {
              event.preventDefault()
              mutate('status', {
                status: new FormData(event.currentTarget).get('status'),
              })
            }}
          >
            <label htmlFor="next-status">Change status</label>
            <select
              id="next-status"
              name="status"
              required
              disabled={busy}
              defaultValue=""
              key={record.status}
            >
              <option value="" disabled>
                Select next status
              </option>
              {(transitions[record.status] || []).map((status) => (
                <option key={status}>{status}</option>
              ))}
            </select>
            <button disabled={busy}>Update status</button>
          </form>
        </div>
      )}
      {record.status === 'Closed' && (
        <p className="notice">
          This case is closed. Staff must reopen it before new messages can be added.
        </p>
      )}
      {user.permissions.includes('notes.read') && (
        <div className="request-tabs conversation-tabs" aria-label="Case conversations">
          <button
            aria-pressed={activeTab === 'conversation'}
            className={activeTab === 'conversation' ? 'tab-current' : ''}
            onClick={() => setActiveTab('conversation')}
          >
            Conversation
          </button>
          <button
            aria-pressed={activeTab === 'notes'}
            className={activeTab === 'notes' ? 'tab-current' : ''}
            onClick={() => setActiveTab('notes')}
          >
            Internal notes <span className="private-label">Staff only</span>
          </button>
        </div>
      )}
      {activeTab === 'conversation' && (
        <Timeline
          title="Conversation"
          items={messages.items}
          page={messagePage}
          hasMore={messages.has_more}
          onPage={setMessagePage}
          onSubmit={(body) => mutate('messages', { body })}
          disabled={
            record.archived ||
            record.status === 'Closed' ||
            !user.permissions.includes('messages.write')
          }
          busy={busy}
        />
      )}
      {activeTab === 'notes' && user.permissions.includes('notes.read') && (
        <Timeline
          title="Internal staff notes"
          internal
          items={notes.items}
          page={notePage}
          hasMore={notes.has_more}
          onPage={setNotePage}
          onSubmit={(body) => mutate('notes', { body })}
          disabled={
            record.archived ||
            record.status === 'Closed' ||
            !user.permissions.includes('notes.write')
          }
          busy={busy}
        />
      )}
      {user.role === 'admin' && (
        <details className="retention-disclosure">
          <summary>Case retention and archive</summary>
          <CaseLifecycle
            record={record}
            busy={busy}
            deletionEnabled={deletionEnabled}
            onAction={mutate}
          />
        </details>
      )}
    </section>
  )
}
