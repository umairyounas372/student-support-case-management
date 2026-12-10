const roles = {
  student: ['Student workspace', 'Your support requests and messages will appear here when case management is available.'],
  staff: ['Support staff workspace', 'Your assigned cases will appear here when case management is available.'],
  admin: ['Administrator workspace', 'Account management, case assignment and audit review are the next development milestones.'],
}

export default function AccountHome({ user }) {
  const [title, description] = roles[user.role] || ['Account', 'Contact your administrator for assistance.']
  return <section className="card workspace">
    <span className="eyebrow">SIGNED IN · {user.role}</span>
    <h1>Hello, {user.full_name}</h1>
    <h2>{title}</h2><p>{description}</p>
    <div className="notice">Authentication is ready. Case workflows are still being developed. Use synthetic data only.</div>
  </section>
}
