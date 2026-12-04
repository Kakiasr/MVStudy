"""关键词 vs 向量检索的评测 harness（自制数据阶段）。

能证明什么：评测流程本身能跑对——同一套题分别喂给两种方案，统计 top-3
命中数/分母、答案是否获材料支持，并按类别汇总。

不能证明什么：当前嵌入器是哈希替身，与关键词同属"字面重叠"，
所以这份报告**不能**用来宣称"向量比关键词强"。语义优势留给 31 号票
在真实标注题 + 真模型上验证（Spec 的 Testing Decisions 就是这么排的）。

题集格式：每条 {"question": str, "kind": str, "expected": None | {"material_id", "locator"}}
expected=None 表示这题本就无依据（无依据题两套方案都不该命中、不该支持）。
"""
from __future__ import annotations

from typing import Any

from .embedding import ControlledEmbedder
from .index import build_index
from .retrieval import search
from .vector_search import vector_search


def _top3_hit(hits: list[Any], expected: dict | None) -> bool:
    """命中判定：expected 为 None 时，任何命中都算误命中。"""
    if expected is None:
        return False
    for chunk in hits:
        if chunk.material_id != expected["material_id"]:
            continue
        locator = expected.get("locator")
        if locator is None or locator in chunk.locator:
            return True
    return False


def evaluate(
    questions: list[dict],
    materials: list[Any],
    actor: dict,
    case_id: str,
    version: int,
    embedder: ControlledEmbedder,
    top_k: int = 3,
) -> dict[str, Any]:
    """跑两套方案并汇总；返回 {details, by_kind, summary}。"""
    index = build_index(materials, embedder)
    details: list[dict[str, Any]] = []
    by_kind: dict[str, dict[str, Any]] = {}

    for item in questions:
        question = item["question"]
        kind = item["kind"]
        expected = item.get("expected")

        keyword_hits = search(question, materials, actor, top_k=top_k)
        vector_hits = vector_search(
            question, index, actor, case_id, version, embedder.model_id, top_k=top_k
        )
        keyword_ok = _top3_hit([chunk for _, chunk in keyword_hits], expected)
        vector_ok = _top3_hit(vector_hits, expected)
        # 支持 = 回答有材料依据：有依据题命中才算；无依据题本就无依据，恒为 False
        supported = vector_ok if expected is not None else False

        details.append({
            "question": question,
            "kind": kind,
            "keyword": keyword_ok,
            "vector": vector_ok,
            "supported": supported,
        })

        bucket = by_kind.setdefault(
            kind, {"total": 0, "keyword_hits": 0, "vector_hits": 0, "supported": 0}
        )
        bucket["total"] += 1
        bucket["keyword_hits"] += int(keyword_ok)
        bucket["vector_hits"] += int(vector_ok)
        bucket["supported"] += int(supported)

    for bucket in by_kind.values():
        total = bucket["total"]
        bucket["rate"] = round(bucket["vector_hits"] / total, 2) if total else 0.0

    return {
        "details": details,
        "by_kind": by_kind,
        "summary": {
            "total": len(questions),
            "keyword_hits": sum(int(d["keyword"]) for d in details),
            "vector_hits": sum(int(d["vector"]) for d in details),
            "supported": sum(int(d["supported"]) for d in details),
            "note": "自制数据 + 哈希替身：仅验证评测流程，不证明语义优势。",
        },
    }
