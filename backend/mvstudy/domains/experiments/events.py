"""3 号产生的终态事件（E1 的生产责任在 3 号，接收能力 E1 归 8 号）。

15 号票（8 号）被 01/08/12 阻塞，尚未交付 record_event。此处先把事件结构与
唯一 event_id 固定下来，executor 在终态调用 emit_run_finished；8 号 E1 就绪后
只替换 _publish 内部为 record_event(event)，事件契约不变。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Callable

# 8 号 E1 就绪后注入 record_event；此前为 no-op，不影响本模块测试。
_publisher: Callable[[dict[str, Any]], None] | None = None


def set_publisher(fn: Callable[[dict[str, Any]], None] | None) -> None:
    global _publisher
    _publisher = fn


def build_run_finished(run: dict[str, Any]) -> dict[str, Any]:
    """E1：run.finished，成功/失败带 run_id；只含最少元信息，无原图/参数值/提示词。"""
    return {
        "event_id": f"evt_{uuid.uuid4().hex[:12]}",
        "type": "run.finished",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "user_id": run["owner_id"],
        "class_id": run.get("class_id"),
        "case_id": run.get("case_id"),
        "version": run.get("version"),
        "run_id": run["run_id"],
        "status": "succeeded" if run["status"] == "succeeded" else "failed",
    }


def emit_run_finished(run: dict[str, Any]) -> None:
    event = build_run_finished(run)
    if _publisher is not None:
        _publisher(event)
    return event
