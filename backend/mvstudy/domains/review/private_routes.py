"""Authenticated R1/R2 endpoints. The demo has its own in-memory routes."""
from __future__ import annotations

import uuid
from datetime import timezone

from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy import select
from werkzeug.exceptions import RequestEntityTooLarge

from .records import ReviewRecord
from .review_service import review_source, rule_version_for
from .routes import _error, _review_payload, _validate_paste

private_review_api = Blueprint("private_review", __name__, url_prefix="/api")
MAX_REVIEW_BYTES = 512 * 1024


@private_review_api.errorhandler(RequestEntityTooLarge)
def _too_large(_error_obj):
    return _error("payload_too_large", "请求内容不能超过512KB。", 413)


def _read_json():
    # Use a separate JSON limit; multipart uploads have their own larger limit.
    if request.content_length is not None and request.content_length > MAX_REVIEW_BYTES:
        raise RequestEntityTooLarge()
    if not request.is_json:
        return None
    raw = request.stream.read(MAX_REVIEW_BYTES + 1)
    if len(raw) > MAX_REVIEW_BYTES:
        raise RequestEntityTooLarge()
    try:
        return current_app.json.loads(raw)
    except ValueError:
        return None


def _response(record: ReviewRecord):
    return {
        **_review_payload(record.review_id, None, record.language, record.rule_version,
                          record.findings, record.created_at.astimezone(timezone.utc)),
        "file_id": None,
    }


@private_review_api.post("/reviews")
def create_private_review():
    actor = g.current_actor
    if actor is None:
        return _error("unauthenticated", "请先登录。", 401)
    body = _read_json()
    parsed, error = _validate_paste(body)
    if error:
        return error
    if "submission_id" in body or "file_id" in body:
        return _error("invalid_source", "此入口只接受粘贴代码。", 400)

    source, language = parsed
    record = ReviewRecord(
        review_id=str(uuid.uuid4()),
        creator_id=actor["user_id"],
        mode="paste",
        language=language,
        rule_version=rule_version_for(language),
        status="completed",
        findings=review_source(source, language),
    )
    with current_app.extensions["session_factory"]() as session:
        session.add(record)
        session.flush()
        payload = _response(record)
        session.commit()
    return jsonify(payload), 201


@private_review_api.get("/reviews/<review_id>")
def get_private_review(review_id: str):
    actor = g.current_actor
    if actor is None:
        return _error("unauthenticated", "请先登录。", 401)
    with current_app.extensions["session_factory"]() as session:
        record = session.scalar(select(ReviewRecord).where(
            ReviewRecord.review_id == review_id,
            ReviewRecord.creator_id == actor["user_id"],
            ReviewRecord.mode == "paste",
        ))
        if record is None:
            return _error("not_found", "评审记录不存在。", 404)
        return jsonify(_response(record))
