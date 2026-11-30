"""异步执行与状态推进（03 号票本地样例）。

契约要求"独立进程执行"和超时控制。03 号票先用后台执行单元贯通软件路径；
20 号票接 PostgreSQL 持久队列后替换为独立 worker 进程，execute() 入口不变。
"""
from __future__ import annotations

import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable

from flask import Flask

from . import events, store
from .operator import ENTRYPOINTS

_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="exp-run")


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def execute(app: Flask, run_id: str) -> None:
    """提交一个运行到后台执行单元，完成后原子更新终态与产物。"""
    _POOL.submit(_run, app, run_id)


def _run(app: Flask, run_id: str) -> None:
    run = store.get_run(app, run_id)
    if not run:
        return
    started = store.now()
    store.update_run(app, run_id, status="running", started_at=_iso())
    spec = run["spec"]
    output_dir = app.extensions.get("experiments_output_dir") or tempfile.gettempdir()
    output_path = os.path.join(output_dir, f"{run_id}.png")
    try:
        entry = ENTRYPOINTS[spec["entry"]]
        info = entry(run["input_path"], run["params"], output_path)
        file_id = store.new_id("file")
        with store._lock(app):
            store._files(app)[file_id] = {
                "file_id": file_id, "owner_id": run["owner_id"],
                "path": output_path, "media_type": "image/png",
            }
        elapsed_ms = int((store.now() - started) * 1000)
        store.update_run(
            app, run_id, status="succeeded", ended_at=_iso(),
            elapsed_ms=elapsed_ms,
            outputs=[{"file_id": file_id, "label": "边缘图"}],
            error=None, detail=info,
        )
        events.emit_run_finished(store.get_run(app, run_id))
    except Exception as exc:  # 失败进入终态，释放资源，带原因（20 号票复用此终态逻辑）
        elapsed_ms = int((store.now() - started) * 1000)
        store.update_run(
            app, run_id, status="failed", ended_at=_iso(),
            elapsed_ms=elapsed_ms, outputs=[],
            error={"code": "algorithm_error", "message": str(exc)[:300] or "算法执行失败。"},
        )
        events.emit_run_finished(store.get_run(app, run_id))
