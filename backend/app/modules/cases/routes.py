"""Case API. Record checks are applied to all reads and mutations."""

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from ...extensions import db, limiter
from ...models import SupportCase, User
from ...security.sessions import roles_required
from ..auth.validation import InputError
from . import services
from .validation import CATEGORIES, TRANSITIONS, page_number
from ..users.services import deletion_allowed
from . import lifecycle

cases_bp = Blueprint("cases", __name__)


@cases_bp.get("/options")
@login_required
def options():
    return jsonify(
        categories=CATEGORIES,
        transitions=TRANSITIONS,
        deletion_enabled=deletion_allowed(),
    )


@cases_bp.get("")
@login_required
def list_cases():
    page = page_number(request.args.get("page", 1))
    status = request.args.get("status")
    if status and status not in TRANSITIONS:
        raise InputError("Invalid status filter.")
    if request.args.get("archived", "false") not in {"true", "false"}:
        raise InputError("Invalid archive filter.")
    archived = request.args.get("archived") == "true"
    query = services.scoped_cases().where(
        SupportCase.archived_at.is_not(None)
        if archived
        else SupportCase.archived_at.is_(None)
    )
    if status:
        query = query.where(SupportCase.status == status)
    rows = db.session.scalars(
        query.order_by(SupportCase.updated_at.desc(), SupportCase.id)
        .offset((page - 1) * 20)
        .limit(21)
    ).all()
    return jsonify(
        items=[services.serialise(case) for case in rows[:20]],
        page=page,
        has_more=len(rows) > 20,
    )


@cases_bp.post("")
@roles_required("student")
def create():
    case = services.create_case(request.get_json(silent=True))
    return jsonify(case=services.serialise(case, detail=True)), 201


@cases_bp.get("/staff")
@roles_required("admin")
def available_staff():
    page = page_number(request.args.get("page", 1))
    rows = db.session.scalars(
        db.select(User)
        .where(User.role == "staff", User.is_active.is_(True))
        .order_by(User.full_name, User.id)
        .offset((page - 1) * 50)
        .limit(51)
    ).all()
    return jsonify(
        items=[{"id": user.id, "full_name": user.full_name} for user in rows[:50]],
        page=page,
        has_more=len(rows) > 50,
    )


@cases_bp.get("/<case_id>")
@login_required
def detail(case_id):
    case = services.get_case(case_id)
    data = services.serialise(case, detail=True)
    if current_user.role == "admin":
        services.event(case, "administrator_case_viewed")
        db.session.commit()
    return jsonify(case=data)


@cases_bp.post("/<case_id>/assignment")
@roles_required("admin")
def assignment(case_id):
    case = services.get_case(case_id)
    services.assign(case, request.get_json(silent=True))
    return jsonify(case=services.serialise(case, detail=True))


@cases_bp.post("/<case_id>/status")
@roles_required("staff", "admin")
def status(case_id):
    case = services.get_case(case_id)
    services.set_status(case, request.get_json(silent=True))
    return jsonify(case=services.serialise(case, detail=True))


def timeline(case_id, internal):
    case = services.get_case(case_id)
    if request.method == "POST":
        services.add_entry(case, request.get_json(silent=True), internal)
        return jsonify(case=services.serialise(case, detail=True)), 201
    return jsonify(
        services.entries(case, page_number(request.args.get("page", 1)), internal)
    )


@cases_bp.route("/<case_id>/messages", methods=["GET", "POST"])
@login_required
def messages(case_id):
    return timeline(case_id, False)


@cases_bp.route("/<case_id>/notes", methods=["GET", "POST"])
@roles_required("staff", "admin")
def notes(case_id):
    return timeline(case_id, True)


@cases_bp.post("/<case_id>/archive")
@roles_required("admin")
def archive(case_id):
    case = services.get_case(case_id)
    lifecycle.archive(case, request.get_json(silent=True))
    return jsonify(case=services.serialise(case, detail=True))


@cases_bp.post("/<case_id>/restore")
@roles_required("admin")
def restore(case_id):
    case = services.get_case(case_id)
    lifecycle.restore(case, request.get_json(silent=True))
    return jsonify(case=services.serialise(case, detail=True))


@cases_bp.post("/<case_id>/delete")
@roles_required("admin")
@limiter.limit("5 per 15 minutes")
def delete(case_id):
    lifecycle.delete(services.get_case(case_id), request.get_json(silent=True))
    return jsonify(
        message="Synthetic case and its messages/notes deleted. Minimal audit history retained."
    )
