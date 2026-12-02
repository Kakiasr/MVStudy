"""可控嵌入器：不依赖外部模型，把文字确定性映射成向量，供开发测试用。

为什么用哈希而不是真模型：真模型要授权、要额度、结果不可离线复现；
可控嵌入器用固定算法，同一段文字永远得到同一个向量，方便把检索流程先跑通。
正式环境换成从配置加载的适配器时，只需保持 model_id + embed(text) 这两个接口不变。
"""
from __future__ import annotations

import re
import zlib

_TOKEN = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")


def _features(text: str) -> set[str]:
    """拆出单字/词与相邻二字组合，作为向量的"特征"。

    为什么要二字组合：中文里"高""阈""值"单字太常见，容易误命中；
    加上"高阈""阈值"这样的相邻组合，语义相近的文本才有更多重叠特征。
    """
    items = _TOKEN.findall(text.lower())
    feats = set(items)
    feats.update(a + b for a, b in zip(items, items[1:]))
    return feats


def _normalize(vec: list[float]) -> tuple[float, ...]:
    """归一化成单位向量，这样两个向量的点积就等于余弦相似度。"""
    norm = sum(x * x for x in vec) ** 0.5
    if norm == 0.0:
        return tuple(vec)
    return tuple(x / norm for x in vec)


class ControlledEmbedder:
    """用确定性哈希把文本映射成定长向量的嵌入器。"""

    def __init__(self, dim: int = 64, model_id: str = "controlled-hash-v1") -> None:
        if dim <= 0:
            raise ValueError("dim must be positive")
        self.dim = dim
        self.model_id = model_id

    def embed(self, text: str) -> tuple[float, ...]:
        vec = [0.0] * self.dim
        for feat in _features(text):
            slot = zlib.crc32(feat.encode("utf-8")) % self.dim
            vec[slot] += 1.0
        return _normalize(vec)
