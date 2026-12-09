"""SQLite 存储层。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT    NOT NULL CHECK (length(note) > 0),
    category     TEXT    NOT NULL CHECK (length(category) > 0),
    date         TEXT    NOT NULL
);
"""


@dataclass(frozen=True)
class Expense:
    """一条开销记录。"""

    id: int
    amount_cents: int
    note: str
    category: str
    date: date


class LedgerStore:
    """封装数据库连接和记账相关操作。"""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(str(self.path))
        self._connection.row_factory = sqlite3.Row
        self._connection.executescript(_SCHEMA)
        self._connection.commit()

    def __enter__(self) -> LedgerStore:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    def add_expense(
        self,
        amount_cents: int,
        note: str,
        category: str,
        day: date,
    ) -> Expense:
        """写入一条记录并返回它。"""
        cursor = self._connection.execute(
            "INSERT INTO expenses (amount_cents, note, category, date) "
            "VALUES (?, ?, ?, ?)",
            (amount_cents, note, category, day.isoformat()),
        )
        self._connection.commit()
        return Expense(
            id=int(cursor.lastrowid),
            amount_cents=amount_cents,
            note=note,
            category=category,
            date=day,
        )

    def get_expense(self, expense_id: int) -> Expense | None:
        """按 ID 读取记录；不存在时返回 None。"""
        row = self._connection.execute(
            "SELECT id, amount_cents, note, category, date "
            "FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
        if row is None:
            return None
        return Expense(
            id=int(row["id"]),
            amount_cents=int(row["amount_cents"]),
            note=row["note"],
            category=row["category"],
            date=date.fromisoformat(row["date"]),
        )
