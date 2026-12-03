"""Standalone MVP API. Reviews source text only; it never executes submissions."""
from __future__ import annotations

import difflib
import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from .review_service import review_source, rule_version_for

review_api = Blueprint("review_demo", __name__, url_prefix="/api")

ALLOWED_LANGUAGES = {"python", "javascript", "typescript", "java", "c", "cpp"}


@review_api.get("/health")
def health():
    return jsonify({"status": "ok", "service": "task-seven-review-api"})


def _error(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def _validate_paste(body):
    if not isinstance(body, dict):
        return None, _error("invalid_json", "请求内容必须是 JSON 对象。", 400)
    source = body.get("source")
    language = body.get("language", "python")
    if not isinstance(source, str) or not source.strip():
        return None, _error("invalid_source", "source 必须是非空文本。", 400)
    if not isinstance(language, str):
        return None, _error("invalid_language", "language 必须是文本。", 400)
    if language not in ALLOWED_LANGUAGES:
        return None, _error("unsupported_language", "暂不支持该语言。", 400)
    return (source, language), None


def _review_payload(review_id, submission_id, language, rule_version, findings, created_at):
    return {
        "review_id": review_id,
        "submission_id": submission_id,
        "status": "completed",
        "language": language,
        "rule_version": rule_version,
        "dimensions": ["static_correctness_hints", "style"],
        "findings": findings,
        "summary": f"静态检查完成，发现 {len(findings)} 项可供参考的建议。",
        "is_ai_assisted": False,
        "execution_performed": False,
        "created_at": created_at.isoformat(),
    }


@review_api.post("/reviews")
def create_review():
    body = request.get_json(silent=True)
    parsed, error = _validate_paste(body)
    if error:
        return error
    source, language = parsed
    review_id = str(uuid.uuid4())
    result = _review_payload(
        review_id, body.get("submission_id"), language, rule_version_for(language),
        review_source(source, language), datetime.now(timezone.utc),
    )
    current_app.extensions["review_demo_records"][review_id] = result
    return jsonify(result), 201


@review_api.get("/reviews/<review_id>")
def get_review(review_id: str):
    result = current_app.extensions["review_demo_records"].get(review_id)
    if result is None:
        return jsonify({"error": {"code": "not_found", "message": "评审记录不存在。"}}), 404
    return jsonify(result)


@review_api.post("/reviews/diff")
def compare_submissions():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": {"code": "invalid_json", "message": "请求内容必须是 JSON 对象。"}}), 400
    before, after = body.get("before"), body.get("after")
    if not isinstance(before, str) or not isinstance(after, str):
        return jsonify({"error": {"code": "invalid_diff", "message": "before 和 after 必须是文本。"}}), 400
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), fromfile="提交前", tofile="提交后", lineterm=""))
    # The first two lines are file headers. Only inspect change markers after them.
    changes = diff[2:]
    added = sum(line.startswith("+") for line in changes)
    removed = sum(line.startswith("-") for line in changes)
    return jsonify({"summary": f"共 {added} 行新增，{removed} 行删除。", "diff": diff[:1000]})


@review_api.errorhandler(413)
def too_large(_error):
    return jsonify({"error": {"code": "payload_too_large", "message": "请求内容不能超过512KB。"}}), 413
