"""运行记录与本地受控文件的临时存储（03/13 号票的本地样例路径）。

正式版由 20 号票替换为 PostgreSQL runs（行锁 + SKIP LOCKED）与 01 号 F1 文件能力。
本模块只提供本域内部使用的接口；对外只经 routes.py 的 A1–A3 暴露。
"""
from __future__ import annotations

import os
import threading
import time
import uuid
from typing import Any

KEY_RUNS = "experiments_runs"
KEY_FILES = "experiments_files"


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _runs(app) -> dict[str, dict[str, Any]]:
    return app.extensions.setdefault(KEY_RUNS, {})


def _files(app) -> dict[str, dict[str, Any]]:
    return app.extensions.setdefault(KEY_FILES, {})


def _lock(app) -> threading.RLock:
    key = "experiments_lock"
    if key not in app.extensions:
        app.extensions[key] = threading.RLock()
    return app.extensions[key]


def register_local_file(path: str, owner_id: str, media_type: str = "image/png") -> str:
    """本地样例：把已有文件路径登记成 file_id。01 号 F1 就绪后由 F1 上传替代。"""
    from flask import current_app
    file_id = new_id("file")
    with _lock(current_app):
        _files(current_app)[file_id] = {
            "file_id": file_id, "owner_id": owner_id, "path": path,
            "media_type": media_type,
        }
    return file_id


def get_file(app, file_id: str) -> dict[str, Any] | None:
    with _lock(app):
        return _files(app).get(file_id)


def create_run(app, run: dict[str, Any]) -> None:
    with _lock(app):
        _runs(app)[run["run_id"]] = run


def update_run(app, run_id: str, **fields: Any) -> None:
    with _lock(app):
        if run_id in _runs(app):
            _runs(app)[run_id].update(fields)


def get_run(app, run_id: str) -> dict[str, Any] | None:
    with _lock(app):
        run = _runs(app).get(run_id)
        return dict(run) if run else None


def list_runs(app, owner_id: str) -> list[dict[str, Any]]:
    with _lock(app):
        return [dict(r) for r in _runs(app).values() if r["owner_id"] == owner_id]


def now() -> float:
    return time.monotonic()
