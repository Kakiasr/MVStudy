from flask import Blueprint, g, jsonify, request

from . import inspect_files

submissions_api = Blueprint("submissions", __name__, url_prefix="/api/submissions")


def _error(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@submissions_api.post("/inspect-files")
def inspect_selected_file():
    actor = g.get("current_actor")
    if actor is None:
        return _error("unauthenticated", "请先登录。", 401)
    if "submission.write" not in actor["permissions"]:
        return _error("forbidden", "当前账号没有提交作业权限。", 403)

    # This preview has its own limit. The persistent F1 upload limit still applies to F1.
    request.max_content_length = inspect_files.MAX_UPLOAD_BYTES + 64 * 1024
    request.max_form_parts = 1
    files = request.files.getlist("file")
    if len(files) != 1 or not files[0].filename:
        return _error("invalid_files", "请选择一个文件进行检查。", 400)
    upload = files[0]
    try:
        report = inspect_files.inspect_attachment(
            upload.filename, upload.read(inspect_files.MAX_UPLOAD_BYTES + 1)
        )
    except inspect_files.InspectionError as error:
        code = "payload_too_large" if error.status == 413 else "invalid_files"
        return _error(code, str(error), error.status)
    return jsonify(report), 200, {"Cache-Control": "no-store"}
