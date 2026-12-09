"""命令行入口与 add 命令。"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

from .money import MoneyError, format_amount, parse_amount
from .store import LedgerStore
from .table import render_table

DEFAULT_DB = "ledger.db"
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("条数必须是正整数") from None
    if value <= 0:
        raise argparse.ArgumentTypeError("条数必须是正整数")
    if value > 2**63 - 1:
        raise argparse.ArgumentTypeError("条数过大")
    return value


class UsageError(Exception):
    """命令行参数用法错误。"""


class LedgerError(Exception):
    """预期内的业务错误。"""


class LedgerArgumentParser(argparse.ArgumentParser):
    """把 argparse 的常见错误转成中文，并交给 main 统一输出。"""

    def error(self, message: str) -> None:
        required = re.fullmatch(r"the following arguments are required: (.+)", message)
        if required:
            message = f"缺少参数：{required.group(1)}"
        elif message.startswith("unrecognized arguments: "):
            message = "无法识别的参数：" + message.removeprefix(
                "unrecognized arguments: "
            )
        raise UsageError(message)


def build_parser() -> argparse.ArgumentParser:
    parser = LedgerArgumentParser(
        prog="python -m ledger",
        description="大学生日常开销记账工具。",
    )
    parser.add_argument(
        "--db",
        metavar="PATH",
        default=None,
        help="数据库路径（默认 ./ledger.db）",
    )

    subparsers = parser.add_subparsers(dest="command", required=True, metavar="命令")
    add_parser = subparsers.add_parser("add", help="记一笔开销", description="记一笔开销")
    add_parser.add_argument("amount", metavar="金额", help="金额（元，最多两位小数）")
    add_parser.add_argument("note", metavar="说明", help="说明")
    add_parser.add_argument(
        "-c",
        "--category",
        default="其他",
        metavar="分类",
        help="分类（默认：其他）",
    )
    add_parser.add_argument(
        "-d",
        "--date",
        dest="date_text",
        default=None,
        metavar="日期",
        help="日期 YYYY-MM-DD（默认今天）",
    )

    list_parser = subparsers.add_parser(
        "list", help="列出最近的记录", description="列出最近的记录"
    )
    list_parser.add_argument(
        "-n",
        "--limit",
        type=_positive_int,
        default=10,
        metavar="条数",
        help="显示条数（默认 10）",
    )
    return parser


def resolve_db_path(cli_value: str | None, env: Mapping[str, str]) -> Path:
    """按 --db > LEDGER_DB > ./ledger.db 的优先级解析数据库路径。"""
    raw = cli_value or env.get("LEDGER_DB") or DEFAULT_DB
    return Path(raw).expanduser()


def _parse_date(text: str) -> date:
    raw = text.strip()
    if not _DATE_PATTERN.fullmatch(raw):
        raise LedgerError("日期格式应为 YYYY-MM-DD")
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise LedgerError(f"日期不存在：{raw}") from None


def main(
    argv: Sequence[str] | None = None,
    env: Mapping[str, str] | None = None,
    *,
    today: date | None = None,
) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except UsageError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2

    environment = os.environ if env is None else env
    current_day = today or date.today()
    db_path = resolve_db_path(args.db, environment)

    try:
        if args.command == "add":
            return _cmd_add(args, db_path, current_day)
        if args.command == "list":
            return _cmd_list(args, db_path)
        raise AssertionError(f"未知命令：{args.command}")
    except (MoneyError, LedgerError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    except sqlite3.Error as error:
        print(f"错误：数据库操作失败：{error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"错误：文件操作失败：{error}", file=sys.stderr)
        return 2


def _cmd_add(args: argparse.Namespace, db_path: Path, today: date) -> int:
    amount_cents = parse_amount(args.amount)

    note = args.note.strip()
    if not note:
        raise LedgerError("说明不能为空")

    category = args.category.strip() or "其他"
    day = _parse_date(args.date_text) if args.date_text is not None else today

    with LedgerStore(db_path) as store:
        expense = store.add_expense(
            amount_cents=amount_cents,
            note=note,
            category=category,
            day=day,
        )

    print(
        f"已记录 #{expense.id}：{expense.date.isoformat()} "
        f"{expense.category} {format_amount(expense.amount_cents)} 元 {expense.note}"
    )
    return 0


def _cmd_list(args: argparse.Namespace, db_path: Path) -> int:
    with LedgerStore(db_path) as store:
        expenses = store.list_recent(args.limit)

    if not expenses:
        print("还没有记录。")
        return 0

    rows = [
        [
            str(expense.id),
            expense.date.isoformat(),
            expense.category,
            format_amount(expense.amount_cents),
            expense.note,
        ]
        for expense in expenses
    ]
    print(
        render_table(
            ["编号", "日期", "分类", "金额(元)", "说明"],
            rows,
            aligns=["right", "left", "left", "right", "left"],
        )
    )
    return 0
