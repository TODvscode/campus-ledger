"""支持中文显示宽度的等宽文本表格。"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence


def display_width(text: str) -> int:
    """按终端显示宽度计算字符串宽度（全角字符占 2 列）。"""
    width = 0
    for character in text:
        if unicodedata.combining(character):
            continue
        width += 2 if unicodedata.east_asian_width(character) in ("W", "F") else 1
    return width


def pad(text: str, width: int, align: str = "left") -> str:
    """把文本补齐到指定显示宽度。"""
    padding = max(0, width - display_width(text))
    if align == "right":
        return " " * padding + text
    return text + " " * padding


def render_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    aligns: Sequence[str] | None = None,
) -> str:
    """渲染等宽表格；表头左对齐，数据按 ``aligns`` 对齐。"""
    column_count = len(headers)
    widths = [display_width(header) for header in headers]
    for row in rows:
        for index in range(column_count):
            widths[index] = max(widths[index], display_width(str(row[index])))

    if aligns is None:
        aligns = ["left"] * column_count

    lines = [
        "  ".join(
            pad(str(header), widths[index]).rstrip()
            for index, header in enumerate(headers)
        ).rstrip()
    ]
    for row in rows:
        lines.append(
            "  ".join(
                pad(str(cell), widths[index], aligns[index])
                for index, cell in enumerate(row)
            ).rstrip()
        )
    return "\n".join(lines)
