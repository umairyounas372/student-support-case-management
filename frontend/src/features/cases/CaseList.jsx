export default function CaseList({ items, selectedId, onSelect }) {
  if (!items.length)
    return (
      <div className="card empty">
        <h2>No requests here yet</h2>
        <p>
          No cases match this view. Choose another filter or create a request if
          available.
        </p>
      </div>
    )
  return (
    <ul className="case-list request-list">
      {items.map((item) => (
        <li key={item.id}>
          <button
            className={`case-item ${selectedId === item.id ? 'selected' : ''}`}
            onClick={() => onSelect(item.id)}
            aria-pressed={selectedId === item.id}
          >
            <span className="request-icon" aria-hidden="true">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
              >
                <path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5" />
              </svg>
            </span>
            <span className="request-summary">
              <strong>{item.category} support</strong>
              <span>
                {item.student_name || 'Your support request'} &middot; Updated{' '}
                {new Date(item.updated_at).toLocaleDateString()}
              </span>
              <span className="case-id">{item.id}</span>
              {item.assigned_staff_name && (
                <span>Adviser: {item.assigned_staff_name}</span>
              )}
            </span>
            <span className="badge" data-status={item.status}>
              {item.status}
            </span>
            <span className="row-arrow" aria-hidden="true">
              &rsaquo;
            </span>
          </button>
        </li>
      ))}
    </ul>
  )
}
