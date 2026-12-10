import { useEffect, useState } from 'react'
import { api } from '../../services/api'
import AccountForm from './AccountForm'
import PasswordResetForm from './PasswordResetForm'
import DeleteConfirmation from '../../components/DeleteConfirmation'

export default function AccountsPage({ onExpired }) {
  const [items, setItems] = useState([])
  const [selected, setSelected] = useState(null)
  const [creating, setCreating] = useState(false)
  const [page, setPage] = useState(1)
  const [more, setMore] = useState(false)
  const [deletionEnabled, setDeletionEnabled] = useState(false)
  const [revision, setRevision] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api(`/api/admin/users?page=${page}`).then(data => {
      if (active) { setItems(data.items); setMore(data.has_more); setDeletionEnabled(data.deletion_enabled) }
    }).catch(failure => {
      if (active) { if (failure.status === 401) onExpired(); else setError(failure.message) }
    }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, revision, onExpired])

  async function mutate(path, body, deleting = false) {
    setBusy(true); setError(''); setNotice('')
    try {
      const data = await api(path, { method: 'POST', body })
      if (data.session_revoked) { onExpired(); return true }
      setSelected(deleting ? null : data.user)
      setCreating(false)
      setRevision(value => value + 1)
      setNotice(data.message || 'Account saved. Existing sessions for this account have been revoked.')
      return true
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
      return false
    } finally { setBusy(false) }
  }
  function choose(account) { setSelected(account); setCreating(false); setError(''); setNotice('') }
  return <section>
    <div className="workspace-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>Accounts</h1><p>Provision access, maintain roles and revoke accounts securely.</p></div><button disabled={busy} onClick={() => { setSelected(null); setCreating(true); setError(''); setNotice('') }}>Create account</button></div>
    {error && <p role="alert" className="error">{error}</p>}{notice && <p role="status" className="notice">{notice}</p>}
    <div className="case-layout"><aside className="card case-sidebar">
      <button className="secondary" disabled={busy} onClick={() => { setSelected(null); setRevision(value => value + 1) }}>Refresh accounts</button>
      {loading ? <p role="status">Loading accounts...</p> : <ul className="case-list">{items.map(account => <li key={account.id}><button className={`case-item ${selected?.id === account.id ? 'selected' : ''}`} disabled={busy} onClick={() => choose(account)}>
        <strong>{account.full_name}</strong><span>{account.login}</span><span className="small">{account.role} | {account.is_active ? 'Active' : 'Inactive'}</span></button></li>)}</ul>}
      <div className="pagination"><button className="secondary" disabled={page === 1 || busy} onClick={() => { setSelected(null); setPage(value => value - 1) }}>Previous</button><span>{page}</span><button className="secondary" disabled={!more || busy} onClick={() => { setSelected(null); setPage(value => value + 1) }}>Next</button></div>
    </aside><div className="card">
      {creating ? <><h2>Create an account</h2><AccountForm key="new" busy={busy} onSubmit={body => mutate('/api/admin/users', body)} /></>
        : selected ? <><h2>{selected.full_name}</h2><p className="case-id">{selected.id}</p><p className="small">Saving changes ends this account's existing sessions. Reassign open staff cases before deactivation or changing role.</p>
          <AccountForm key={`${selected.id}-${selected.version}`} account={selected} busy={busy} onSubmit={body => mutate(`/api/admin/users/${selected.id}/update`, body)} />
          <PasswordResetForm key={`reset-${selected.id}`} busy={busy} onSubmit={body => mutate(`/api/admin/users/${selected.id}/reset-password`, { ...body, version: selected.version })} />
          <div className="timeline"><h3>Account retention</h3><p className="small">Accounts with case history are retained as inactive. Synthetic deletion requires an inactive, unreferenced account.</p>
            {deletionEnabled && !selected.is_active ? <DeleteConfirmation key={selected.id} targetId={selected.id} label="account" busy={busy} onConfirm={body => mutate(`/api/admin/users/${selected.id}/delete`, { ...body, version: selected.version }, true)} /> : <p className="small">Deletion is unavailable unless a synthetic dataset is declared and the account is inactive.</p>}</div>
        </> : <div className="empty">Select an account or create a new one.</div>}
    </div></div>
  </section>
}
