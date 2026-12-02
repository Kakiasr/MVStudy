"""Syntax-only checks for pasted C and Java source."""
from __future__ import annotations

from collections.abc import Iterator
from time import monotonic
from typing import NamedTuple

import tree_sitter_c
import tree_sitter_java
from tree_sitter import Language, Parser

_LANGUAGES = {
    "c": Language(tree_sitter_c.language()),
    "java": Language(tree_sitter_java.language()),
}
_MAX_DIAGNOSTICS = 20
_MISSING_TOKENS = {
    ";": ("可能缺少分号", "检查上一条语句或声明是否需要以分号结束。"),
    ")": ("可能缺少右圆括号", "检查函数参数、条件或表达式的圆括号是否配对。"),
    "]": ("可能缺少右方括号", "检查数组声明或下标的方括号是否配对。"),
    "}": ("可能缺少右花括号", "检查类、函数或代码块的花括号是否闭合。"),
}


class SyntaxFinding(NamedTuple):
    line: int
    rule: str
    title: str
    description: str
    suggestion: str


def syntax_findings(source: str, language: str) -> Iterator[SyntaxFinding]:
    """Read the source in memory and report the parser's recovery points."""
    parser = Parser(_LANGUAGES[language])
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    data = normalized.encode("utf-8", errors="replace")
    deadline = monotonic() + 0.5
    try:
        tree = parser.parse(
            lambda offset, _point: data[offset:offset + 4096],
            progress_callback=lambda _offset, _has_error: monotonic() >= deadline,
        )
    except ValueError:
        yield SyntaxFinding(
            1, "syntax-incomplete", "语法检查未完成", "这段代码未能在限定时间内解析。",
            "请缩小检查范围后重试。",
        )
        return

    found = 0
    pending = [tree.root_node]
    while pending and found < _MAX_DIAGNOSTICS:
        node = pending.pop()
        if node.is_missing and node.type in _MISSING_TOKENS:
            title, suggestion = _MISSING_TOKENS[node.type]
            finding = SyntaxFinding(
                node.start_point.row + 1, "missing-token", title,
                f"解析器在这一带预期看到 {node.type}。", suggestion,
            )
        elif node.is_error or node.is_missing:
            finding = SyntaxFinding(
                node.start_point.row + 1, "syntax-error", "可能存在语法错误",
                "解析器无法识别这一带的代码结构。",
                "先检查标记行和上一行的分号、括号及声明写法，改完后再评审。",
            )
        else:
            if node.has_error:
                pending.extend(child for child in reversed(node.children) if child.has_error or child.is_missing)
            continue
        yield finding
        found += 1
