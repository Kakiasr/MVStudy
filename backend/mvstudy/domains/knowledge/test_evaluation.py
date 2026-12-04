"""21 号票第 6 步：关键词 vs 向量评测 harness。

这份 harness 用自制题验证"评测流程本身"能跑对；它证明不了语义优势
（哈希替身与关键词同为字面重叠），语义优势留给 31 号票真模型验证。
"""
import unittest

from .embedding import ControlledEmbedder
from .evaluation import evaluate
from .fixtures import COURSE_MATERIALS, STUDENT


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        self.embedder = ControlledEmbedder()

    def test_评测报告含逐题明细与两套方案对照(self):
        questions = [
            {"question": "高阈值的作用", "kind": "lecture",
             "expected": {"material_id": "m-lecture", "locator": "1.2"}},
            {"question": "量子纠缠的哲学意义", "kind": "none", "expected": None},
        ]
        report = evaluate(
            questions, COURSE_MATERIALS, STUDENT, "edge-case", 1, self.embedder
        )
        self.assertEqual(len(report["details"]), 2)
        detail = report["details"][0]
        self.assertIn("keyword", detail)   # 关键词是否 top3 命中
        self.assertIn("vector", detail)    # 向量是否 top3 命中
        self.assertIn("supported", detail) # 回答是否有材料支持

    def test_按类别统计命中数除以分母(self):
        questions = [
            {"question": "高阈值的作用", "kind": "lecture",
             "expected": {"material_id": "m-lecture", "locator": "1.2"}},
            {"question": "低阈值为何设成高阈值一半", "kind": "lecture",
             "expected": {"material_id": "m-lecture", "locator": "1.2"}},
            {"question": "量子纠缠的哲学意义", "kind": "none", "expected": None},
        ]
        report = evaluate(
            questions, COURSE_MATERIALS, STUDENT, "edge-case", 1, self.embedder
        )
        lecture = report["by_kind"]["lecture"]
        self.assertEqual(lecture["total"], 2)
        self.assertLessEqual(lecture["keyword_hits"], 2)
        self.assertLessEqual(lecture["vector_hits"], 2)
        self.assertIn("rate", lecture)

    def test_无依据题两套方案都不应命中且不支持(self):
        questions = [
            {"question": "量子纠缠的哲学意义", "kind": "none", "expected": None}
        ]
        report = evaluate(
            questions, COURSE_MATERIALS, STUDENT, "edge-case", 1, self.embedder
        )
        detail = report["details"][0]
        self.assertFalse(detail["keyword"])
        self.assertFalse(detail["vector"])
        self.assertFalse(detail["supported"])


if __name__ == "__main__":
    unittest.main()
