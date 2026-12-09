"""金额解析与格式化：内部统一使用整数分。"""

from __future__ import annotations

import re
from decimal import Decimal

_AMOUNT_PATTERN = re.compile(r"^\d+(?:\.\d{1,2})?$")
_MAX_CENTS = 2**63 - 1


class MoneyError(ValueError):
    """金额输入不合法。"""


def parse_amount(text: str) -> int:
    """把元金额转换为整数分。

    Raises:
        MoneyError: 输入不是正数、最多两位小数，或超出 SQLite 整数范围。
    """
    raw = text.strip()
    if not raw or not _AMOUNT_PATTERN.fullmatch(raw):
        raise MoneyError("金额必须是数字，且最多两位小数")

    cents = int(Decimal(raw) * 100)
    if cents <= 0:
        raise MoneyError("金额必须大于 0")
    if cents > _MAX_CENTS:
        raise MoneyError("金额过大")
    return cents


def format_amount(cents: int) -> str:
    """把整数分格式化为两位小数的元文本。"""
    return f"{cents // 100}.{cents % 100:02d}"
