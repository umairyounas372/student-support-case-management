import DeleteConfirmation from '../../components/DeleteConfirmation'

export default function CaseLifecycle({ record, busy, deletionEnabled, onAction }) {
  return (
    <section className="timeline">
      <h3>Case retention</h3>
      {record.archived ? (
        <>
          <p className="small">
            Restoring preserves the closed status and all history. Reopen separately if
            further support is needed.
          </p>
          <button
            className="secondary"
            disabled={busy}
            onClick={() => onAction('restore', {})}
          >
            Restore case
          </button>
          {deletionEnabled ? (
            <div className="timeline">
              <DeleteConfirmation
                targetId={record.id}
                label="case"
                busy={busy}
                onConfirm={(body) => onAction('delete', body)}
              />
            </div>
          ) : (
            <p className="small">
              Deletion is disabled. Only an operator-declared synthetic dataset can
              enable prototype deletion.
            </p>
          )}
        </>
      ) : record.status === 'Closed' ? (
        <>
          <p className="small">
            Archive to remove this closed case from normal lists while preserving its
            history.
          </p>
          <button
            className="secondary"
            disabled={busy}
            onClick={() => onAction('archive', {})}
          >
            Archive closed case
          </button>
        </>
      ) : (
        <p className="small">
          Close the case before archiving. Open cases cannot be deleted.
        </p>
      )}
    </section>
  )
}
