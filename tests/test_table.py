from __future__ import annotations

from ledger.table import display_width, render_table


def test_display_width_counts_cjk_as_two() -> None:
    assert display_width("abc") == 3
    assert display_width("餐饮") == 4
    assert display_width("A餐") == 3


def test_render_table_aligns_columns() -> None:
    output = render_table(
        ["编号", "分类", "金额"],
        [["1", "餐饮", "12.50"], ["12", "交通", "3.00"]],
        aligns=["right", "left", "right"],
    )

    assert output == (
        "编号  分类  金额\n"
        "   1  餐饮  12.50\n"
        "  12  交通   3.00"
    )
