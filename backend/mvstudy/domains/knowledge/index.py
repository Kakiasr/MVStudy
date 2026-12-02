"""带版本的向量索引：把材料切成片段，为每段算好向量并记下模型身份。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .chunking import chunk_material
from .models import Chunk, Material


@dataclass(frozen=True)
class IndexedChunk:
    """一个已算好向量的片段，frozen 防止建好后被意外改动。"""
    chunk: Chunk
    vector: tuple[float, ...]
    model_id: str


@dataclass(frozen=True)
class VectorIndex:
    """索引整体：片段清单 + 建索引时用的模型身份 + 嵌入器本身。

    为什么要存 model_id 和 embedder：查询时必须用同一个模型把问题变成向量，
    不同模型产出的向量不在同一个坐标系，混用会得到无意义的结果。
    """
    entries: tuple[IndexedChunk, ...]
    model_id: str
    embedder: Any


def build_index(materials: list[Material], embedder: Any) -> VectorIndex:
    """遍历材料、逐段切分、逐段算向量，组成索引。"""
    entries: list[IndexedChunk] = []
    for material in materials:
        for chunk in chunk_material(material):
            entries.append(
                IndexedChunk(
                    chunk=chunk,
                    vector=embedder.embed(f"{chunk.title} {chunk.content}"),
                    model_id=embedder.model_id,
                )
            )
    return VectorIndex(
        entries=tuple(entries),
        model_id=embedder.model_id,
        embedder=embedder,
    )
