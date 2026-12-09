from __future__ import annotations

import pytest

from ledger.money import MoneyError, format_amount, parse_amount


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12", 1200),
        ("12.5", 1250),
        ("12.50", 1250),
        ("0.01", 1),
        ("0012.30", 1230),
        ("999999.99", 99_999_999),
    ],
)
def test_parse_amount_accepts_positive_amounts(text: str, expected: int) -> None:
    assert parse_amount(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "   ", "abc", "0", "0.00", "-1", "+1", "12.345", "1,000", "12.", ".5"],
)
def test_parse_amount_rejects_invalid_amounts(text: str) -> None:
    with pytest.raises(MoneyError):
        parse_amount(text)


@pytest.mark.parametrize(
    ("cents", "expected"),
    [(0, "0.00"), (5, "0.05"), (100, "1.00"), (1250, "12.50")],
)
def test_format_amount(cents: int, expected: str) -> None:
    assert format_amount(cents) == expected
