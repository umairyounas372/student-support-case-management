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
    api(`/api/admin/users?page=${page}`)
      .then((data) => {
        if (active) {
          setItems(data.items)
          setMore(data.has_more)
          setDeletionEnabled(data.deletion_enabled)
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
  }, [page, revision, onExpired])

  async function mutate(path, body, deleting = false) {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const data = await api(path, { method: 'POST', body })
      if (data.session_revoked) {
        onExpired()
        return true
      }
      setSelected(deleting ? null : data.user)
      setCreating(false)
      setRevision((value) => value + 1)
      setNotice(
        data.message ||
          'Account saved. Existing sessions for this account have been revoked.',
      )
      return true
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
      return false
    } finally {
      setBusy(false)
    }
  }
  function choose(account) {
    setSelected(account)
    setCreating(false)
    setError('')
    setNotice('')
  }
  return (
    <section>
      <div className="workspace-heading">
        <div>
          <h1>Accounts</h1>
          <p>Manage people and the access they need.</p>
        </div>
        {!creating && (
          <button
            disabled={busy}
            onClick={() => {
              setSelected(null)
              setCreating(true)
              setError('')
              setNotice('')
            }}
          >
            Create account
          </button>
        )}
      </div>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="notice">
          {notice}
        </p>
      )}
      {creating ? (
        <div className="focused-workspace">
          <button
            className="back-link"
            disabled={busy}
            onClick={() => setCreating(false)}
          >
            &larr; Accounts
          </button>
          <div className="card account-create">
            <h2>Create an account</h2>
            <p>
              Provide a temporary password. The user will replace it at first sign-in.
            </p>
            <AccountForm
              key="new"
              busy={busy}
              onSubmit={(body) => mutate('/api/admin/users', body)}
            />
          </div>
        </div>
      ) : (
        <div className={`accounts-layout ${selected ? 'has-editor' : ''}`}>
          <div className="card accounts-table">
            <div className="table-toolbar">
              <span>
                {loading ? 'Loading accounts...' : 'University support accounts'}
              </span>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => {
                  setLoading(true)
                  setSelected(null)
                  setRevision((value) => value + 1)
                }}
              >
                Refresh accounts
              </button>
            </div>
            <div className="table-scroll">
              <table>
                <caption className="sr-only">University support accounts</caption>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Username</th>
                    <th>Role</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((account) => (
                    <tr
                      key={account.id}
                      className={selected?.id === account.id ? 'selected-row' : ''}
                    >
                      <td>
                        <button
                          className="table-name"
                          disabled={busy}
                          onClick={() => choose(account)}
                        >
                          {account.full_name}
                        </button>
                      </td>
                      <td>{account.login}</td>
                      <td>{account.role_name || account.role}</td>
                      <td>
                        <span
                          className={`badge ${account.is_active ? 'status-active' : 'status-inactive'}`}
                        >
                          {account.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                    </tr>
                  ))}
                  {!loading && !items.length && (
                    <tr>
                      <td colSpan={4}>No accounts found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <button
                className="secondary"
                disabled={page === 1 || busy}
                onClick={() => {
                  setSelected(null)
                  setLoading(true)
                  setPage((value) => value - 1)
                }}
              >
                Previous
              </button>
              <span>Page {page}</span>
              <button
                className="secondary"
                disabled={!more || busy}
                onClick={() => {
                  setSelected(null)
                  setLoading(true)
                  setPage((value) => value + 1)
                }}
              >
                Next
              </button>
            </div>
          </div>
          {selected && (
            <aside
              className="card account-editor"
              aria-labelledby="edit-account-heading"
            >
              <div className="workspace-heading">
                <h2 id="edit-account-heading">Edit account</h2>
                <button
                  className="icon-button secondary"
                  aria-label="Close account editor"
                  disabled={busy}
                  onClick={() => setSelected(null)}
                >
                  &times;
                </button>
              </div>
              <p>
                {selected.full_name}
                <span className="muted-block">{selected.login}</span>
              </p>
              <p className="small">
                Saving changes ends this account's existing sessions. Reassign open
                staff cases before changing their role or deactivating them.
              </p>
              <AccountForm
                key={`${selected.id}-${selected.version}`}
                account={selected}
                busy={busy}
                onSubmit={(body) =>
                  mutate(`/api/admin/users/${selected.id}/update`, body)
                }
              />
              <details className="retention-disclosure">
                <summary>Reset password</summary>
                <PasswordResetForm
                  key={`reset-${selected.id}`}
                  busy={busy}
                  onSubmit={(body) =>
                    mutate(`/api/admin/users/${selected.id}/reset-password`, {
                      ...body,
                      version: selected.version,
                    })
                  }
                />
              </details>
              <details className="retention-disclosure">
                <summary>Account retention</summary>
                <p className="small">
                  Accounts with case history are retained as inactive. Synthetic
                  deletion requires an inactive, unreferenced account.
                </p>
                {deletionEnabled && !selected.is_active ? (
                  <DeleteConfirmation
                    key={selected.id}
                    targetId={selected.id}
                    label="account"
                    busy={busy}
                    onConfirm={(body) =>
                      mutate(
                        `/api/admin/users/${selected.id}/delete`,
                        { ...body, version: selected.version },
                        true,
                      )
                    }
                  />
                ) : (
                  <p className="small">
                    Deletion is unavailable unless a synthetic dataset is declared and
                    the account is inactive.
                  </p>
                )}
              </details>
            </aside>
          )}
        </div>
      )}
    </section>
  )
}
