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
    Promise.all([api(`/api/cases?page=${page}&status=${encodeURIComponent(status)}&archived=${archived}`), api('/api/cases/options')])
      .then(([cases, settings]) => {
        if (active) { setItems(cases.items); setHasMore(cases.has_more); setOptions(settings) }
      }).catch(failure => {
        if (!active) return
        if (failure.status === 401) onExpired()
        else setError(failure.message)
      }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, status, archived, revision, user.permissions, onExpired])

  function resetView() { setSelected(null); setCreating(false); setPage(1); setLoading(true); setError('') }
  if (!user.permissions.includes('cases.read')) return <section className="card"><h1>Your account</h1><p>Case access is disabled for this account. Contact an administrator to update your permissions.</p></section>
  return <section className="case-workspace">
    <div className="workspace-heading"><div><span className="eyebrow">{user.role} WORKSPACE</span><h1>Support cases</h1><p>{user.role === 'student' ? 'Ask for help and keep track of your support.' : user.role === 'staff' ? 'Manage the cases assigned to you.' : 'Review requests and assign the right support.'}</p></div>
      {user.permissions.includes('cases.create') && <button onClick={() => { setCreating(true); setSelected(null) }}>New request</button>}</div>
    <p className="small">Prototype: use synthetic data only. This service is not for emergencies.</p>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="case-layout">
      <aside className="card case-sidebar" aria-label="Case list">
        <label htmlFor="filter-status">Filter by status</label>
        <select id="filter-status" value={status} onChange={event => { resetView(); setStatus(event.target.value) }}><option value="">All statuses</option>{Object.keys(options.transitions).map(value => <option key={value}>{value}</option>)}</select>
        <label className="checkbox-label"><input type="checkbox" checked={archived} onChange={event => { resetView(); setArchived(event.target.checked) }} />Show archived cases</label>
        <button className="secondary" onClick={() => { setError(''); setRevision(value => value + 1) }}>Refresh list</button>
        {loading ? <p role="status">Loading cases...</p> : <CaseList items={items} selectedId={selected} onSelect={id => { setCreating(false); setSelected(id) }} />}
        <div className="pagination"><button className="secondary" disabled={page === 1 || loading} onClick={() => { setSelected(null); setPage(value => value - 1) }}>Previous</button><span>{page}</span><button className="secondary" disabled={!hasMore || loading} onClick={() => { setSelected(null); setPage(value => value + 1) }}>Next</button></div>
      </aside>
      <div>{creating ? <NewCaseForm categories={options.categories} onExpired={onExpired} onCancel={() => setCreating(false)} onCreated={record => { setCreating(false); setSelected(record.id); setRevision(value => value + 1) }} />
        : selected ? <CaseDetail key={selected} caseId={selected} user={user} transitions={options.transitions} deletionEnabled={options.deletion_enabled} onExpired={onExpired} onChanged={() => setRevision(value => value + 1)} onDeleted={() => { setSelected(null); setRevision(value => value + 1) }} />
          : <div className="card empty"><h2>Your next step</h2><p>{user.role === 'student' ? 'Choose a case to view updates, or submit a new request.' : 'Choose a case to view its conversation and available actions.'}</p></div>}</div>
    </div>
  </section>
}
