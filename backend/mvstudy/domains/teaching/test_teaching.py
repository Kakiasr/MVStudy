"""04 号验收测试：Mock 掉数据库和 9 号的提交读取，直接跑通全流程。"""
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from flask import Flask, g

from ..submissions import SubmissionError
from . import services
from .models import Grade
from .routes import teaching_api

TEACHER = {"user_id": "u-t01", "role_id": "teacher", "permissions": ["grade.write"], "classes": [{"class_id": "c1", "relation": "teacher"}]}


def submission(assignment_id="a1", student_id="u-s01", submission_id="s1", revision=1):
    return {
        "submission_id": submission_id, "assignment_id": assignment_id,
        "student_id": student_id, "revision": revision,
    }


class TeachingTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.register_blueprint(teaching_api)
        self.client = self.app.test_client()

        self.mock_session = MagicMock()
        self.app.extensions["session_factory"] = lambda: self.mock_session

        # 注入 actor
        @self.app.before_request
        def before():
            g.current_actor = TEACHER

    def _assignment(self, class_id="c1"):
        mock_assign = MagicMock()
        mock_assign.class_id = class_id
        return mock_assign

    def _grade(self, score="0", comment="请补充实验说明"):
        grade = Grade(submission_id="s1", grader_id="u-t01")
        grade.score = Decimal(score)
        grade.comment = comment
        return grade

    def test_grade_submission_success(self):
        mock_assign = self._assignment()
        self.mock_session.get.side_effect = (
            lambda model, ident: mock_assign if model.__name__ == "Assignment" else None
        )

        with patch.object(services, "get_submission", return_value=submission()), \
                patch.object(services, "list_submissions", return_value=[submission()]):
            resp = self.client.put("/api/submissions/s1/grade", json={"score": 95, "comment": "很棒"})

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json["score"], 95.0)
        self.mock_session.commit.assert_called_once()

    def test_grade_submission_stale_version_conflict(self):
        self.mock_session.get.side_effect = (
            lambda model, ident: self._assignment() if model.__name__ == "Assignment" else None
        )

        with patch.object(services, "get_submission", return_value=submission()), \
                patch.object(services, "list_submissions",
                             return_value=[submission(revision=1), submission(submission_id="s2", revision=2)]):
            resp = self.client.put("/api/submissions/s1/grade", json={"score": 90})

        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json["error"]["code"], "stale_submission")
        self.mock_session.commit.assert_not_called()

    def test_grade_submission_cross_class_teacher_not_found(self):
        self.mock_session.get.side_effect = (
            lambda model, ident: self._assignment(class_id="c2") if model.__name__ == "Assignment" else None
        )

        with patch.object(services, "get_submission", return_value=submission()), \
                patch.object(services, "list_submissions", return_value=[submission()]):
            resp = self.client.put("/api/submissions/s1/grade", json={"score": 90})

        self.assertEqual(resp.status_code, 404)

    def test_create_assignment_success(self):
        # 模拟查出 2 个学生
        mock_stu1, mock_stu2 = MagicMock(), MagicMock()
        mock_stu1.user_id, mock_stu2.user_id = "u-s01", "u-s02"
        self.mock_session.scalars.return_value.all.return_value = [mock_stu1, mock_stu2]

        payload = {
            "class_id": "c1", "case_id": "edge", "version": 1,
            "kind": "experiment", "title": "实验1", "instructions": "交代码",
            "due_at": (datetime.now() + timedelta(days=7)).isoformat()
        }
        resp = self.client.post("/api/assignments", json=payload)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json["recipient_count"], 2)

    def test_gradebook_success(self):
        # 1. 模拟作业存在
        self.mock_session.get.side_effect = (
            lambda model, ident: self._assignment() if model.__name__ == "Assignment" else None
        )

        # 2. 模拟名单里有 1 个学生
        mock_r1 = MagicMock()
        mock_r1.student_id = "u-s01"
        self.mock_session.scalars.return_value.all.return_value = [mock_r1]

        # 3. 该学生没有提交
        with patch.object(services, "list_submissions", return_value=[]):
            resp = self.client.get("/api/assignments/a1/gradebook")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json["items"]), 1)
        self.assertEqual(resp.json["items"][0]["status"], "missing")

    def test_gradebook_latest_version_and_zero_score(self):
        self.mock_session.get.side_effect = (
            lambda model, ident: self._assignment() if model.__name__ == "Assignment"
            else (self._grade() if model.__name__ == "Grade" else None)
        )
        mock_r1 = MagicMock()
        mock_r1.student_id = "u-s01"
        self.mock_session.scalars.return_value.all.return_value = [mock_r1]

        with patch.object(services, "list_submissions", return_value=[
            submission(submission_id="s1", revision=1),
            submission(submission_id="s2", revision=2),
        ]):
            resp = self.client.get("/api/assignments/a1/gradebook")

        self.assertEqual(resp.status_code, 200)
        item = resp.json["items"][0]
        self.assertEqual(item["submission_id"], "s2")
        self.assertEqual(item["status"], "graded")
        self.assertEqual(item["score"], 0.0)

    def test_get_grade_pending(self):
        self.mock_session.get.return_value = None
        with patch.object(services, "get_submission", return_value=submission()):
            resp = self.client.get("/api/submissions/s1/grade")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json, {
            "submission_id": "s1", "status": "pending", "score": None, "comment": None,
        })

    def test_get_grade_graded(self):
        self.mock_session.get.return_value = self._grade()
        with patch.object(services, "get_submission", return_value=submission()):
            resp = self.client.get("/api/submissions/s1/grade")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json["status"], "graded")
        self.assertEqual(resp.json["score"], 0.0)
        self.assertEqual(resp.json["comment"], "请补充实验说明")

    def test_get_grade_outside_scope_not_found(self):
        error = SubmissionError("not_found", "提交不存在。", 404)
        with patch.object(services, "get_submission", side_effect=error):
            resp = self.client.get("/api/submissions/s1/grade")

        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.json["error"]["code"], "not_found")

    def test_invalid_score(self):
        resp = self.client.put("/api/submissions/s-123/grade", json={"score": 101})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json["error"]["code"], "invalid_score")
