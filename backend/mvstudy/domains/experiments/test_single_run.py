"""03 号票 / 13 号票的公开测试入口。

来源：.scratch/mvstudy/issues/03-single-run.md、13-registry.md、docs/task-03-spec.md、
docs/interfaces.md（A1 GET /algorithms、A2 POST /runs、A3 GET /runs）。

测试只依赖本域公开入口，01 号接入 JWT 后无需修改（身份经 X-Actor 注入，结构同 U2）。
"""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest

from PIL import Image

from mvstudy.domains.experiments import (
    create_experiments_app,
    list_algorithms,
    register_local_file,
)
from mvstudy.domains.experiments.events import build_run_finished


def actor(user_id: str = "u1", role: str = "student") -> dict[str, str]:
    return {"X-Actor": json.dumps({"user_id": user_id, "role_id": role})}


class RegistryTest(unittest.TestCase):
    """13 号票：按版本查登记算法。"""

    def setUp(self):
        self.client = create_experiments_app().test_client()

    def test_a1_lists_registered_algorithm_with_json_schema(self):
        response = self.client.get("/api/algorithms", headers=actor())
        self.assertEqual(response.status_code, 200)
        items = {item["algorithm_id"]: item for item in response.json["items"]}
        self.assertIn("edge", items)
        edge = items["edge"]
        self.assertEqual(edge["algorithm_version"], "1")
        self.assertEqual(edge["timeout_s"], 30)
        self.assertTrue(edge["output_schema"]["items"])
        params = edge["input_schema"]["properties"]["params"]["properties"]
        self.assertEqual(params["low"]["default"], 50)
        self.assertEqual(params["high"]["default"], 150)
        self.assertEqual((params["low"]["minimum"], params["low"]["maximum"]), (0, 255))

    def test_registry_is_stable_across_app_restart(self):
        before = list_algorithms()
        create_experiments_app()  # 模拟服务重启后的新应用
        self.assertEqual(list_algorithms(), before)

    def test_a1_rejects_unknown_case_version(self):
        response = self.client.get("/api/algorithms?case_id=nope&version=999", headers=actor())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json["error"]["code"], "not_found")

    def test_unknown_algorithm_version_is_rejected(self):
        response = self.client.post("/api/runs", json={
            "case_id": "edge-case", "version": 1,
            "algorithm_id": "edge", "algorithm_version": "9",
            "input_file_id": "any", "params": {},
        }, headers=actor())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json["error"]["code"], "not_found")


class SingleRunTest(unittest.TestCase):
    """03 号票：本地样例执行器。"""

    def setUp(self):
        self.app = create_experiments_app()
        self.client = self.app.test_client()
        self._tmp = tempfile.TemporaryDirectory()
        self.dirname = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _edge_png(self, name="input.png") -> str:
        """左半黑、右半白的 8x8 小图，边界在 x=3/4。"""
        path = os.path.join(self.dirname, name)
        img = Image.new("L", (8, 8), 0)
        for y in range(8):
            for x in range(4, 8):
                img.putpixel((x, y), 255)
        img.save(path)
        return path

    def _input(self, path: str, owner: str = "u1") -> str:
        with self.app.app_context():
            return register_local_file(path, owner_id=owner, media_type="image/png")

    def _submit(self, file_id: str, owner: str = "u1", **overrides) -> dict:
        payload = {
            "case_id": "edge-case", "version": 1,
            "algorithm_id": "edge", "algorithm_version": "1",
            "input_file_id": file_id, "params": {"low": 50, "high": 150},
        }
        payload.update(overrides)
        return self.client.post("/api/runs", json=payload, headers=actor(owner)).json

    def _wait_terminal(self, run_id: str, owner: str = "u1") -> dict:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            response = self.client.get(f"/api/runs/{run_id}", headers=actor(owner))
            self.assertEqual(response.status_code, 200)
            data = response.json
            if data["status"] in ("succeeded", "failed"):
                return data
            time.sleep(0.02)
        self.fail(f"run {run_id} 未在时限内进入终态")

    def test_known_pixels_produce_expected_edge_feature(self):
        file_id = self._input(self._edge_png())
        submitted = self._submit(file_id)
        self.assertEqual(submitted["status"], "queued")
        self.assertTrue(submitted["run_id"])

        terminal = self._wait_terminal(submitted["run_id"])
        self.assertEqual(terminal["status"], "succeeded", terminal)
        self.assertIsNone(terminal["error"])
        self.assertIsInstance(terminal["elapsed_ms"], int)
        self.assertTrue(terminal["outputs"])
        self.assertIn("file_id", terminal["outputs"][0])

        # 从本域读取产物（01 号 F1 就绪后改为 F1 下载）
        out_resp = self.client.get(
            f"/api/runs/{submitted['run_id']}/outputs/{terminal['outputs'][0]['file_id']}",
            headers=actor(),
        )
        self.assertEqual(out_resp.status_code, 200)
        out_path = os.path.join(self.dirname, "out.png")
        with open(out_path, "wb") as fh:
            fh.write(out_resp.data)
        out = Image.open(out_path).convert("L")
        edges = [(x, y) for y in range(out.height) for x in range(out.width)
                 if out.getpixel((x, y)) > 0]
        self.assertTrue(edges, "应检测到边界")
        self.assertTrue(all(x in (3, 4) for x, _ in edges),
                        f"边缘应集中在 x=3/4，实际 {sorted({x for x, _ in edges})}")

    def test_out_of_range_params_never_start_process(self):
        file_id = self._input(self._edge_png())
        for bad in ({"low": 50, "high": 300}, {"low": 200, "high": 100}, {"low": "x", "high": 150}):
            response = self.client.post("/api/runs", json={
                "case_id": "edge-case", "version": 1,
                "algorithm_id": "edge", "algorithm_version": "1",
                "input_file_id": file_id, "params": bad,
            }, headers=actor())
            self.assertEqual(response.status_code, 400, bad)
            self.assertEqual(response.json["error"]["code"], "invalid_params", bad)
        listing = self.client.get("/api/runs", headers=actor()).json
        self.assertEqual(listing["total"], 0, "越界参数不得产生任何运行记录")

    def test_unknown_param_is_rejected(self):
        file_id = self._input(self._edge_png())
        response = self.client.post("/api/runs", json={
            "case_id": "edge-case", "version": 1,
            "algorithm_id": "edge", "algorithm_version": "1",
            "input_file_id": file_id, "params": {"low": 50, "high": 150, "shadow": 1},
        }, headers=actor())
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], "invalid_params")

    def test_two_users_get_independent_runs_and_cannot_cross_read(self):
        f1 = self._input(self._edge_png("a.png"), owner="u1")
        f2 = self._input(self._edge_png("b.png"), owner="u2")
        r1 = self._submit(f1, owner="u1")
        r2 = self._submit(f2, owner="u2")
        self.assertNotEqual(r1["run_id"], r2["run_id"])
        self.assertEqual(self._wait_terminal(r1["run_id"], "u1")["status"], "succeeded")
        self.assertEqual(self._wait_terminal(r2["run_id"], "u2")["status"], "succeeded")
        cross = self.client.get(f"/api/runs/{r1['run_id']}", headers=actor("u2"))
        self.assertEqual(cross.status_code, 404)

    def test_failure_reports_reason_and_is_retryable(self):
        bad_file = os.path.join(self.dirname, "not_an_image.txt")
        with open(bad_file, "w", encoding="utf-8") as fh:
            fh.write("this is not an image")
        bad_id = self._input(bad_file)
        failed = self._wait_terminal(self._submit(bad_id)["run_id"])
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["error"]["code"], "algorithm_error")
        self.assertTrue(failed["error"]["message"])

        good_id = self._input(self._edge_png())
        retried = self._wait_terminal(self._submit(good_id)["run_id"])
        self.assertEqual(retried["status"], "succeeded")

    def test_run_finished_event_has_unique_id_and_no_sensitive_data(self):
        base = {
            "owner_id": "u1", "class_id": "c1", "case_id": "edge-case",
            "version": 1, "run_id": "run_x",
        }
        e1 = build_run_finished({**base, "status": "succeeded"})
        e2 = build_run_finished({**base, "status": "failed"})
        self.assertNotEqual(e1["event_id"], e2["event_id"])
        self.assertEqual(e1["type"], "run.finished")
        self.assertEqual((e1["status"], e2["status"]), ("succeeded", "failed"))
        self.assertNotIn("params", e1)
        self.assertNotIn("input_path", e1)

    def test_queue_state_is_distinguishable_from_completed(self):
        file_id = self._input(self._edge_png())
        submitted = self._submit(file_id)
        immediate = self.client.get(f"/api/runs/{submitted['run_id']}", headers=actor()).json
        self.assertIn(immediate["status"], ("queued", "running"))
        self.assertEqual(immediate["outputs"], [])
        self.assertIsNone(immediate["elapsed_ms"])
        self.assertIsNone(immediate["error"])
        final = self._wait_terminal(submitted["run_id"])
        self.assertEqual(final["status"], "succeeded")
        self.assertTrue(final["outputs"])


if __name__ == "__main__":
    unittest.main()
