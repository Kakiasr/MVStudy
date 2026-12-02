"""版本化引用：把命中片段变成可定位引用，换版后仍能精确解析回原文。

三条规矩（对应 12 号票 C2 的语义）：
1. 引用带 case_id + version + material_id + locator，指向"某一版某材料的某个位置"，
   不是模糊的"这篇讲义"——否则换 v2 后会被串到新内容。
2. 已发布的 (case_id, version) 索引永不改写；发布 v2 是新增一个索引条目，不覆盖 v1。
   所以旧引用里记着 version=1，就能回到 v1 的索引里找回原文。
3. 解析时同样要验权限：学生拿着一条指向教师答案的引用，也不能读到 staff 材料。
"""
from __future__ import annotations

from dataclasses import dataclass

from .index import VectorIndex
from .models import Chunk
from .retrieval import STAFF_ROLES


@dataclass(frozen=True)
class Citation:
    """一条可定位引用：哪一版、哪份材料、哪个位置。"""
    case_id: str
    version: int
    material_id: str
    locator: str


def citation_from_chunk(chunk: Chunk) -> Citation:
    """把检索命中的片段转成引用——片段继承材料的版本与可见范围，这里原样带过去。"""
    return Citation(
        case_id=chunk.case_id,
        version=chunk.version,
        material_id=chunk.material_id,
        locator=chunk.locator,
    )


def resolve_citation(
    citation: Citation,
    indexes: dict[tuple[str, int], VectorIndex],
    actor: dict,
) -> Chunk | None:
    """按引用的 (case_id, version) 精确取索引，再定位片段；学生不可读 staff。

    找不到对应版本或片段时返回 None（等价于"这份引用在可见范围内无依据"），
    不抛异常——引用可能来自旧链接，失效是正常情况。
    """
    index = indexes.get((citation.case_id, citation.version))
    if index is None:
        return None

    is_staff = actor.get("role_id") in STAFF_ROLES
    for entry in index.entries:
        chunk = entry.chunk
        if (
            chunk.material_id == citation.material_id
            and chunk.locator == citation.locator
        ):
            if not is_staff and chunk.visibility != "course":
                return None
            return chunk
    return None
