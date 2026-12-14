"""Opt-in fixtures for local Task 09 acceptance in a dedicated PostgreSQL database."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask
from sqlalchemy import text
from sqlalchemy.engine import make_url

from mvstudy.app import create_app
from mvstudy.config import load_config
from mvstudy.domains.platform import create_file, load_current_actor

from .service import create_submission

DEMO_ASSIGNMENT = "task09-edge"
DEMO_FRESH = "task09-threshold"
DEMO_CLOSED = "task09-closed"


def create_demo_app(config=None) -> Flask:
    config = dict(config or {})
    url = make_url(config.get("DATABASE_URL") or load_config()["DATABASE_URL"])
    if not (url.database or "").endswith("_task09_demo") or url.host not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError("任务九演示只允许使用本机 *_task09_demo 数据库。")
    config.setdefault("MAX_FILE_BYTES", 10 * 1024**2)
    config.setdefault("FILE_STORAGE_DIR", str(Path("var/task09-demo-files").resolve()))
    app = create_app(config)
    factory = app.extensions["session_factory"]

    @app.cli.command("seed-task09-demo")
    def seed_command():
        with app.app_context():
            seed_demo_data(factory)
        print("已准备三项本地任务，包括一份 0 分和评语的 v1。")

    return app


def seed_demo_data(factory):
    """Install fixtures only in the dedicated demo database."""
    with factory() as session:
        now = datetime.now(timezone.utc)
        for aid, title, due in (
            (DEMO_ASSIGNMENT, "边缘检测实验 · 重交练习", now + timedelta(days=7)),
            (DEMO_FRESH, "图像阈值分割 · 首次提交", now + timedelta(days=8)),
            (DEMO_CLOSED, "图像去噪 · 已截止", now - timedelta(days=1)),
        ):
            session.execute(text("""
                INSERT INTO assignments (assignment_id, teacher_id, class_id, case_id, version, kind, title, instructions, due_at) VALUES
                (:aid, 'u-t01', 'c1', 'demo-edge', 1, 'experiment', :title, :instructions, :due)
                ON CONFLICT (assignment_id) DO UPDATE SET due_at = EXCLUDED.due_at
            """), {
                "aid": aid, "title": title, "due": due,
                "instructions": "提交实验源码（可打包为 ZIP）及结果图，并说明你使用的参数。",
            })
            session.execute(text("""
                INSERT INTO assignment_recipients VALUES (:aid, 'u-s01') ON CONFLICT DO NOTHING
            """), {"aid": aid})
        session.commit()

        existing = session.scalar(text("""
            SELECT submission_id FROM submissions
            WHERE assignment_id = :aid AND student_id = 'u-s01' AND revision = 1
        """), {"aid": DEMO_ASSIGNMENT})
        if existing is None:
            actor = load_current_actor(session, "u-s01")
            file = create_file(
                session, actor, name="main.py", media_type="text/plain", data=b"threshold = 128\n",
            )
            existing = create_submission(session, actor, DEMO_ASSIGNMENT, {
                "files": [{"file_id": file.file_id, "kind": "code"}], "note": "本地演示的第一版。",
            })["submission_id"]
        session.execute(text("""
            INSERT INTO grades (submission_id, grader_id, score, comment) VALUES (:sid, 'u-t01', 0, '请补充结果图并解释阈值选择。')
            ON CONFLICT DO NOTHING
        """), {"sid": existing})
        session.commit()
