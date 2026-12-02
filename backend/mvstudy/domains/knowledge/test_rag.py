"""21 号票验收测试：同版向量检索、版本化引用、问答事件。

按 TDD 逐条推进：本文件先只放第一条失败测试，实现在后续步骤补齐。
红 → 绿 → 重构，每一步都跑得见。
"""
import unittest

from mvstudy.domains.knowledge.embedding import ControlledEmbedder
from mvstudy.domains.knowledge.index import build_index
from mvstudy.domains.knowledge.vector_search import vector_search
from mvstudy.domains.knowledge.fixtures import COURSE_MATERIALS, STUDENT


class RagTest(unittest.TestCase):
    def test_vector_search_returns_cited_hits(self):
        """同版模型检索：命中片段必须带 material_id / locator 供定位引用。"""
        embedder = ControlledEmbedder()
        index = build_index(COURSE_MATERIALS, embedder)
        hits = vector_search(
            "高阈值的作用",
            index,
            STUDENT,
            case_id="edge-case",
            version=1,
            model_id=embedder.model_id,
        )
        self.assertTrue(hits)
        self.assertLessEqual(len(hits), 3)
        for hit in hits:
            self.assertTrue(hasattr(hit, "material_id"))
            self.assertTrue(hasattr(hit, "locator"))


if __name__ == "__main__":
    unittest.main()
