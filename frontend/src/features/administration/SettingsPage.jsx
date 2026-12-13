import { useEffect, useState } from 'react'
import { api } from '../../services/api'

const labels = {
  'cases.read': 'View scoped cases and conversations',
  'cases.create': 'Submit support requests',
  'cases.status': 'Change case status',
  'messages.write': 'Send public messages',
  'notes.read': 'Read internal notes',
  'notes.write': 'Write internal notes',
}
const blankRole = () => ({
  id: null,
  version: null,
  name: '',
  base_role: 'staff',
  permissions: [],
})
function PermissionPicker({ options, selected, onChange, disabled }) {
  return (
    <fieldset disabled={disabled}>
      <legend>Allowed actions</legend>
      {options.map((value) => (
        <label key={value} className="checkbox-label">
          <input
            type="checkbox"
            checked={selected.includes(value)}
            onChange={(event) =>
              onChange(
                event.target.checked
                  ? [...selected, value]
                  : selected.filter((item) => item !== value),
              )
            }
          />
          {labels[value] || value}
        </label>
      ))}
    </fieldset>
  )
}

export default function SettingsPage({ onExpired }) {
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('roles')
  const [page, setPage] = useState(1)
  const [revision, setRevision] = useState(0)
  const [role, setRole] = useState(blankRole)
  const [selected, setSelected] = useState(null)
  const [roleId, setRoleId] = useState('')
  const [override, setOverride] = useState(false)
  const [allowed, setAllowed] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  useEffect(() => {
    let active = true
    api(`/api/admin/settings?page=${page}`)
      .then((value) => {
        if (active) setData(value)
      })
      .catch((failure) => {
        if (active) {
          if (failure.status === 401) onExpired()
          else setError(failure.message)
        }
      })
    return () => {
      active = false
    }
  }, [page, revision, onExpired])
  async function save(path, body) {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const result = await api(path, { method: 'POST', body })
      setNotice(result.message || 'Role saved. Assigned users must sign in again.')
      setSelected(null)
      setRevision((value) => value + 1)
      if (result.role) setRole(result.role)
    } catch (failure) {
      if (failure.status === 401) onExpired()
      else setError(failure.message)
    } finally {
      setBusy(false)
    }
  }
  function choose(user) {
    setSelected(user)
    setRoleId(user.custom_role_id || '')
    setOverride(user.permission_override !== null)
    setAllowed(user.permissions)
    setError('')
    setNotice('')
  }
  function inherited(id) {
    return (
      data.roles.find((item) => item.id === id)?.permissions ||
      data.defaults[selected.role]
    )
  }
  return (
    <section>
      <h1>Roles &amp; access</h1>
      <p>
        Create custom roles and configure individual user access. Student ownership and
        staff assignment boundaries always apply. Administrator access is reserved and
        protected.
      </p>
      <div className="request-tabs" aria-label="Access settings">
        <button
          className={tab === 'roles' ? 'tab-current' : ''}
          aria-pressed={tab === 'roles'}
          onClick={() => setTab('roles')}
        >
          Custom roles
        </button>
        <button
          className={tab === 'users' ? 'tab-current' : ''}
          aria-pressed={tab === 'users'}
          onClick={() => setTab('users')}
        >
          User access
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      {!data ? (
        <p role="status">Loading settingsâ€¦</p>
      ) : (
        <div className="settings-grid single-panel">
          {tab === 'roles' && (
            <section className="card">
              <h2>Custom roles</h2>
              <label htmlFor="edit-role">Edit a role</label>
              <select
                id="edit-role"
                value={role.id || ''}
                disabled={busy}
                onChange={(event) =>
                  setRole(
                    data.roles.find((item) => item.id === event.target.value) ||
                      blankRole(),
                  )
                }
              >
                <option value="">Create new role</option>
                {data.roles.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name} ({item.base_role})
                  </option>
                ))}
              </select>
              <form
                onSubmit={(event) => {
                  event.preventDefault()
                  save('/api/admin/settings/roles', role)
                }}
              >
                <label htmlFor="role-name">Role name</label>
                <input
                  id="role-name"
                  required
                  maxLength={80}
                  value={role.name}
                  disabled={busy}
                  onChange={(event) => setRole({ ...role, name: event.target.value })}
                />
                <label htmlFor="base-role">Base account scope</label>
                <select
                  id="base-role"
                  value={role.base_role}
                  disabled={busy || !!role.id}
                  onChange={(event) =>
                    setRole({ ...role, base_role: event.target.value, permissions: [] })
                  }
                >
                  <option value="staff">Staff - assigned cases</option>
                  <option value="student">Student - own cases</option>
                </select>
                <PermissionPicker
                  options={data.defaults[role.base_role]}
                  selected={role.permissions}
                  onChange={(permissions) => setRole({ ...role, permissions })}
                  disabled={busy}
                />
                <button disabled={busy}>
                  {busy ? 'Savingâ€¦' : role.id ? 'Save role' : 'Create role'}
                </button>
              </form>
            </section>
          )}
          {tab === 'users' && (
            <section className="card">
              <h2>User access</h2>
              <label htmlFor="access-user">Select an account</label>
              <select
                id="access-user"
                value={selected?.id || ''}
                disabled={busy}
                onChange={(event) => {
                  const user = data.users.find((item) => item.id === event.target.value)
                  if (user) choose(user)
                  else setSelected(null)
                }}
              >
                <option value="">Choose account</option>
                {data.users.map((user) => (
                  <option key={user.id} value={user.id}>
                    {user.full_name} - {user.login} ({user.role})
                  </option>
                ))}
              </select>
              <div className="pagination">
                <button
                  className="secondary"
                  disabled={busy || page === 1}
                  onClick={() => {
                    setSelected(null)
                    setPage((value) => value - 1)
                  }}
                >
                  Previous
                </button>
                <span>{page}</span>
                <button
                  className="secondary"
                  disabled={busy || !data.has_more}
                  onClick={() => {
                    setSelected(null)
                    setPage((value) => value + 1)
                  }}
                >
                  Next
                </button>
              </div>
              {selected &&
                (selected.role === 'admin' ? (
                  <p>
                    Administrator permissions cannot be reduced here. Base account roles
                    are managed in Accounts.
                  </p>
                ) : (
                  <form
                    onSubmit={(event) => {
                      event.preventDefault()
                      save(`/api/admin/settings/users/${selected.id}`, {
                        version: selected.version,
                        role_id: roleId || null,
                        permissions: override ? allowed : null,
                      })
                    }}
                  >
                    <label htmlFor="assigned-role">Role</label>
                    <select
                      id="assigned-role"
                      value={roleId}
                      disabled={busy}
                      onChange={(event) => {
                        setRoleId(event.target.value)
                        if (!override) setAllowed(inherited(event.target.value))
                      }}
                    >
                      <option value="">Default {selected.role}</option>
                      {data.roles
                        .filter((item) => item.base_role === selected.role)
                        .map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.name}
                          </option>
                        ))}
                    </select>
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={override}
                        disabled={busy}
                        onChange={(event) => {
                          setOverride(event.target.checked)
                          if (!event.target.checked) setAllowed(inherited(roleId))
                        }}
                      />
                      Use individual permissions instead of role permissions
                    </label>
                    <PermissionPicker
                      options={data.defaults[selected.role]}
                      selected={allowed}
                      onChange={setAllowed}
                      disabled={busy || !override}
                    />
                    <p className="small">
                      Individual selections replace role permissions within the base
                      scope. Empty selections block case actions. Saving ends existing
                      sessions.
                    </p>
                    <button disabled={busy}>Save user access</button>
                  </form>
                ))}
            </section>
          )}
        </div>
      )}
    </section>
  )
}
