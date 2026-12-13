"""Bounded merged audit pagination; snapshots contain no sensitive support text."""

import re

from flask import Blueprint, jsonify, request
from flask_login import current_user

from ...extensions import db
from ...models import CaseAuditEvent, IdentityAuditEvent
from ...security.sessions import roles_required
from ..auth.services import audit
from ..auth.validation import InputError
from ..cases.services import timestamp
from ..cases.validation import page_number

audit_bp = Blueprint("audit", __name__)


@audit_bp.get("/<source>/<event_id>")
@roles_required("admin")
def detail(source, event_id):
    from .details import event_detail

    return jsonify(details=event_detail(source, event_id))


@audit_bp.get("")
@roles_required("admin")
def list_events():
    page = page_number(request.args.get("page", 1))
    if page > 100:
        raise InputError("Audit browsing is limited to 100 pages. Narrow the filters.")
    source = request.args.get("source", "all")
    outcome = request.args.get("outcome", "")
    action = request.args.get("action", "")
    if source not in ("all", "identity", "cases") or outcome not in (
        "",
        "success",
        "denied",
    ):
        raise InputError("Invalid audit filter.")
    if action and not re.fullmatch(r"[a-z_]{1,60}", action):
        raise InputError("Invalid audit action filter.")
    audit("audit_reviewed", current_user.id)
    db.session.commit()
    rows = []
    limit = page * 25 + 1
    for label, model in (("identity", IdentityAuditEvent), ("cases", CaseAuditEvent)):
        if source != "all" and source != label:
            continue
        query = db.select(model)
        if outcome:
            query = query.where(model.outcome == outcome)
        if action:
            query = query.where(model.action == action)
        events = db.session.scalars(
            query.order_by(model.occurred_at.desc(), model.id.desc()).limit(limit)
        ).all()
        rows.extend(
            {
                "id": event.id,
                "source": label,
                "occurred_at": timestamp(event.occurred_at),
                "actor_id": event.actor_id_snapshot,
                "target_id": event.target_id_snapshot,
                "action": event.action,
                "outcome": event.outcome,
            }
            for event in events
        )
    rows.sort(
        key=lambda row: (row["occurred_at"], row["source"], row["id"]), reverse=True
    )
    return jsonify(
        items=rows[(page - 1) * 25 : page * 25],
        page=page,
        has_more=len(rows) > page * 25,
    )
