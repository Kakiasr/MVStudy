"""21 号票第 3 步：版本化引用。

验收点：替换讲义版本（发布 v2）后，旧 v1 的引用仍能解析回 v1 原文；
且学生不能靠一条指向教师答案的引用读到 staff 材料。
"""
import unittest

from .citation import Citation, citation_from_chunk, resolve_citation
from .embedding import ControlledEmbedder
from .fixtures import COURSE_MATERIALS, STUDENT, TEACHER
from .index import build_index
from .models import Material
from .vector_search import vector_search


def _v2_materials():
    """模拟教师发布 v2：同案例、讲义改了，material_id 按 C2 规则带版本号。"""
    return [
        Material(
            material_id="edge-case-v2-m1", case_id="edge-case", version=2,
            kind="lecture", title="边缘检测讲义 v2", visibility="course",
            content="# 第1章 图像阈值\n## 1.1 双阈值原理\n新版讲义：阈值改用 Otsu 自动选取。",
        ),
        Material(
            material_id="edge-case-v2-m2", case_id="edge-case", version=2,
            kind="answer", title="参考答案 v2", visibility="staff",
            content="新版答案：Otsu 自动阈值。",
        ),
    ]


class VersionedCitationTest(unittest.TestCase):
    def setUp(self):
        self.embedder = ControlledEmbedder()

    def test_换版本后旧引用仍可读(self):
        # 1) 用 v1 建索引并检索，把命中片段转成一条引用
        v1_index = build_index(COURSE_MATERIALS, self.embedder)
        hits = vector_search(
            "高阈值的作用", v1_index, STUDENT, "edge-case", 1, self.embedder.model_id
        )
        self.assertTrue(hits, "v1 应能检索到命中")
        old_citation = citation_from_chunk(hits[0])
        self.assertIsInstance(old_citation, Citation)

        # 2) 教师发布 v2，两版索引共存（旧索引不删——正是 12 号票的语义）
        v2_index = build_index(_v2_materials(), self.embedder)
        indexes = {("edge-case", 1): v1_index, ("edge-case", 2): v2_index}

        # 3) 旧引用必须精确寻址回 v1 的原文，而不是 v2 或落空
        resolved = resolve_citation(old_citation, indexes, STUDENT)
        self.assertIsNotNone(resolved, "换版后旧引用不应失效")
        self.assertEqual(resolved.version, 1, "必须解析到 v1，不能被 v2 串走")
        self.assertEqual(resolved.content, hits[0].content, "内容是 v1 原文")

    def test_学生不能解析教师答案引用(self):
        v1_index = build_index(COURSE_MATERIALS, self.embedder)
        answer_chunk = next(
            entry.chunk for entry in v1_index.entries if entry.chunk.visibility == "staff"
        )
        citation = citation_from_chunk(answer_chunk)
        indexes = {("edge-case", 1): v1_index}

        self.assertIsNone(
            resolve_citation(citation, indexes, STUDENT), "学生不能读教师答案"
        )
        self.assertIsNotNone(
            resolve_citation(citation, indexes, TEACHER), "教师可以读自己的答案"
        )


if __name__ == "__main__":
    unittest.main()
