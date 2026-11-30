"""Ticket 23 acceptance using a migrated, disposable PostgreSQL database."""
from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from mvstudy.app import create_app, create_review_demo
from mvstudy.domains.platform.seed import seed

ROOT = Path(__file__).resolve().parents[1]
TEST_URL = os.getenv("TEST_DATABASE_URL")


@unittest.skipUnless(TEST_URL, "Set TEST_DATABASE_URL to a disposable PostgreSQL database.")
class PrivateReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = {"DATABASE_URL": TEST_URL, "TESTING": True}
        with patch.dict(os.environ, {"DATABASE_URL": TEST_URL}):
            command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
        cls.app = create_app(cls.config)
        cls.addClassCleanup(cls.app.extensions["engine"].dispose)
        with cls.app.extensions["session_factory"]() as session:
            seed(session)

    def setUp(self):
        self.client = self.app.test_client()

    def auth(self, login, password):
        reply = self.client.post("/api/login", json={"login": login, "password": password})
        self.assertEqual(reply.status_code, 200)
        return {"Authorization": "Bearer " + reply.json["access_token"]}

    def test_create_restart_restore_and_creator_only(self):
        teacher = self.auth("t01", "Teach@123")
        student = self.auth("s01", "Stud@123")
        source = 'print(threshold)\n# unique_source_never_stored'
        created = self.client.post("/api/reviews", headers=teacher, json={"source": source})
        self.assertEqual(created.status_code, 201)
        result = created.json
        self.assertIsNone(result["submission_id"])
        self.assertIsNone(result["file_id"])
        self.assertIs(result["execution_performed"], False)
        path = "/api/reviews/" + result["review_id"]

        restarted = create_app(self.config)
        self.addCleanup(restarted.extensions["engine"].dispose)
        client = restarted.test_client()
        own = client.get(path, headers=teacher)
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.json, result)
        other = client.get(path, headers=student)
        missing = client.get("/api/reviews/nonexistent", headers=teacher)
        self.assertEqual((other.status_code, missing.status_code), (404, 404))
        self.assertEqual(other.json, missing.json)
        self.assertEqual(client.get(path).status_code, 401)

        with restarted.extensions["session_factory"]() as session:
            row = session.execute(text("SELECT * FROM reviews WHERE review_id=:id"),
                                  {"id": result["review_id"]}).mappings().one()
            self.assertEqual(row["creator_id"], "u-t01")
            self.assertEqual(row["mode"], "paste")
            self.assertEqual(row["findings"], result["findings"])
            self.assertNotIn("source", row)
            self.assertNotIn("unique_source_never_stored", str(row))

        demo = create_review_demo().test_client().post("/api/reviews", json={"source": source})
        self.assertEqual(demo.status_code, 201)
        self.assertEqual(
            [(item["rule"], item["line_start"]) for item in result["findings"]],
            [(item["rule"], item["line_start"]) for item in demo.json["findings"]],
        )

    def test_login_and_input_validation(self):
        self.assertEqual(self.client.post("/api/reviews", json={"source": "pass"}).status_code, 401)
        headers = self.auth("s01", "Stud@123")
        for body, status, error in (
            ([], 400, "invalid_json"),
            ({"source": " "}, 400, "invalid_source"),
            ({"source": "pass", "language": []}, 400, "invalid_language"),
            ({"source": "pass", "language": "ruby"}, 400, "unsupported_language"),
            ({"source": "pass", "submission_id": "s-1"}, 400, "invalid_source"),
            ({"submission_id": "s-1", "file_id": "f-1"}, 400, "invalid_source"),
            ({"source": "x" * (512 * 1024)}, 413, "payload_too_large"),
        ):
            with self.subTest(error=error):
                reply = self.client.post("/api/reviews", headers=headers, json=body)
                self.assertEqual(reply.status_code, status)
                self.assertEqual(reply.json["error"]["code"], error)


class ReviewLoginGateTest(unittest.TestCase):
    def test_formal_routes_require_login(self):
        app = create_app({"TESTING": True})
        self.addCleanup(app.extensions["engine"].dispose)
        client = app.test_client()
        for response in (
            client.post("/api/reviews", json={"source": "pass"}),
            client.get("/api/reviews/unknown"),
        ):
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.json["error"]["code"], "unauthenticated")
