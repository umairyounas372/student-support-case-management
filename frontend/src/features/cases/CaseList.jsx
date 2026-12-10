export default function CaseList({ items, selectedId, onSelect }) {
  if (!items.length) return <div className="empty">No cases in this view.</div>
  return <ul className="case-list">{items.map(item => <li key={item.id}>
    <button className={`case-item ${selectedId === item.id ? 'selected' : ''}`} onClick={() => onSelect(item.id)} aria-pressed={selectedId === item.id}>
      <span className="case-heading">{item.category}<span className="badge">{item.status}</span></span>
      <span>{item.student_name || 'Your support request'}</span>
      <span className="small">{item.assigned_staff_name ? `Assigned: ${item.assigned_staff_name}` : 'Awaiting assignment'}</span>
      <span className="small">Updated {new Date(item.updated_at).toLocaleString()}</span>
      <span className="case-id">{item.id}</span>
    </button>
  </li>)}</ul>
}
