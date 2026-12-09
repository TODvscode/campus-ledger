from __future__ import annotations

from datetime import date

import pytest

from ledger.cli import main
from ledger.store import LedgerStore


@pytest.fixture
def run_cli(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def run(
        *args: str,
        env: dict[str, str] | None = None,
        today: date = date(2026, 12, 9),
    ) -> tuple[int, str, str]:
        code = main(list(args), env={} if env is None else env, today=today)
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    return run


def test_add_with_all_fields(run_cli, tmp_path) -> None:
    code, out, err = run_cli(
        "add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-08"
    )

    assert code == 0
    assert err == ""
    assert out == "已记录 #1：2026-12-08 餐饮 12.50 元 午饭\n"

    with LedgerStore(tmp_path / "ledger.db") as store:
        expense = store.get_expense(1)

    assert expense is not None
    assert expense.amount_cents == 1250
    assert expense.note == "午饭"
    assert expense.category == "餐饮"
    assert expense.date == date(2026, 12, 8)


def test_add_uses_defaults(run_cli) -> None:
    code, out, err = run_cli("add", "8", "早餐")

    assert code == 0
    assert err == ""
    assert out == "已记录 #1：2026-12-09 其他 8.00 元 早餐\n"


def test_blank_category_falls_back_to_other(run_cli) -> None:
    code, out, _ = run_cli("add", "5", "饮料", "-c", "   ")

    assert code == 0
    assert "其他" in out


def test_custom_db_path_is_created(run_cli, tmp_path) -> None:
    db_path = tmp_path / "nested" / "my-ledger.db"

    code, _, _ = run_cli("--db", str(db_path), "add", "1", "水")

    assert code == 0
    assert db_path.exists()


def test_env_db_path(run_cli, tmp_path) -> None:
    db_path = tmp_path / "env-ledger.db"

    code, _, _ = run_cli("add", "1", "水", env={"LEDGER_DB": str(db_path)})

    assert code == 0
    assert db_path.exists()
    assert not (tmp_path / "ledger.db").exists()


def test_cli_db_path_wins_over_env(run_cli, tmp_path) -> None:
    env_db = tmp_path / "env.db"
    cli_db = tmp_path / "cli.db"

    code, _, _ = run_cli(
        "--db",
        str(cli_db),
        "add",
        "1",
        "水",
        env={"LEDGER_DB": str(env_db)},
    )

    assert code == 0
    assert cli_db.exists()
    assert not env_db.exists()


@pytest.mark.parametrize(
    ("args", "error_prefix"),
    [
        (("add", "abc", "午饭"), "错误：金额"),
        (("add", "0", "午饭"), "错误：金额必须大于 0"),
        (("add", "12.345", "午饭"), "错误：金额"),
        (("add", "12.5", ""), "错误：说明不能为空"),
        (("add", "12.5", "   "), "错误：说明不能为空"),
        (("add", "12.5", "午饭", "-d", "2026/12/08"), "错误：日期格式"),
        (("add", "12.5", "午饭", "-d", "2026-02-30"), "错误：日期不存在"),
        (("add", "12.5"), "错误：缺少参数"),
        ((), "错误："),
        (("unknown",), "错误："),
    ],
)
def test_errors_exit_two_with_error_prefix(
    run_cli, tmp_path, args, error_prefix
) -> None:
    code, out, err = run_cli(*args)

    assert code == 2
    assert out == ""
    assert err.startswith(error_prefix)
    assert not (tmp_path / "ledger.db").exists()
