from __future__ import annotations

from datetime import date

from ledger.store import LedgerStore


def test_add_and_read_expense(tmp_path) -> None:
    db_path = tmp_path / "data" / "ledger.db"

    with LedgerStore(db_path) as store:
        expense = store.add_expense(
            amount_cents=1250,
            note="午饭",
            category="餐饮",
            day=date(2026, 12, 8),
        )

        assert expense.id == 1
        assert expense.amount_cents == 1250
        assert expense.note == "午饭"
        assert expense.category == "餐饮"
        assert expense.date == date(2026, 12, 8)
        assert store.get_expense(expense.id) == expense

    assert db_path.exists()


def test_data_persists_across_connections(tmp_path) -> None:
    db_path = tmp_path / "ledger.db"

    with LedgerStore(db_path) as store:
        store.add_expense(800, "早餐", "餐饮", date(2026, 12, 9))

    with LedgerStore(db_path) as store:
        expense = store.get_expense(1)

    assert expense is not None
    assert expense.amount_cents == 800
    assert expense.note == "早餐"
    assert expense.category == "餐饮"
    assert expense.date == date(2026, 12, 9)


def test_ids_increment(tmp_path) -> None:
    with LedgerStore(tmp_path / "ledger.db") as store:
        first = store.add_expense(100, "水", "其他", date(2026, 12, 9))
        second = store.add_expense(200, "地铁", "交通", date(2026, 12, 9))

    assert first.id == 1
    assert second.id == 2


def test_get_missing_expense_returns_none(tmp_path) -> None:
    with LedgerStore(tmp_path / "ledger.db") as store:
        assert store.get_expense(999) is None
