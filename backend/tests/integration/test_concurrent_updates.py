"""Two real request threads must not silently overwrite the same case version."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app.extensions import db
from app.models import CaseAuditEvent, SupportCase
from conftest import post
from test_cases import prepared, account_client


def test_simultaneous_status_writes_allow_only_one_version(app):
    _, _, first, case = prepared(app)
    second = account_client(app, "staff")
    barrier = Barrier(2)

    def update(client):
        barrier.wait(timeout=10)
        return post(
            client,
            f'/api/cases/{case["id"]}/status',
            {
                "version": case["version"],
                "status": "In Progress",
            },
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(update, (first, second)))
    assert statuses == [200, 409]
    with app.app_context():
        record = db.session.get(SupportCase, case["id"])
        assert record.version == case["version"] + 1
        assert (
            db.session.scalar(
                db.select(db.func.count())
                .select_from(CaseAuditEvent)
                .where(
                    CaseAuditEvent.target_id_snapshot == case["id"],
                    CaseAuditEvent.action == "case_status_changed",
                )
            )
            == 1
        )
