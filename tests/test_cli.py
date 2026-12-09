from __future__ import annotations

from datetime import date, timedelta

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


def test_list_empty(run_cli) -> None:
    code, out, err = run_cli("list")

    assert code == 0
    assert err == ""
    assert out == "还没有记录。\n"


def test_list_shows_records_newest_first(run_cli) -> None:
    run_cli("add", "3", "地铁", "-c", "交通", "-d", "2026-12-08")
    run_cli("add", "12.5", "午饭", "-c", "餐饮", "-d", "2026-12-09")
    run_cli("add", "5", "饮料", "-c", "其他", "-d", "2026-12-09")

    code, out, err = run_cli("list")

    assert code == 0
    assert err == ""
    lines = out.splitlines()
    assert lines[0].split() == ["编号", "日期", "分类", "金额(元)", "说明"]
    assert lines[1].split()[:4] == ["3", "2026-12-09", "其他", "5.00"]
    assert lines[2].split()[:4] == ["2", "2026-12-09", "餐饮", "12.50"]
    assert lines[3].split()[:4] == ["1", "2026-12-08", "交通", "3.00"]
    assert lines[1].endswith("饮料")


def test_list_defaults_to_ten_records(run_cli, tmp_path) -> None:
    with LedgerStore(tmp_path / "ledger.db") as store:
        for index in range(12):
            store.add_expense(
                amount_cents=100 + index,
                note=f"账目{index + 1:02d}",
                category="其他",
                day=date(2026, 12, 1) + timedelta(days=index),
            )

    code, out, err = run_cli("list")

    assert code == 0
    assert err == ""
    lines = out.splitlines()
    assert len(lines) == 11
    assert "账目12" in out
    assert "账目03" in out
    assert "账目02" not in out
    assert "账目01" not in out


def test_list_limit_option(run_cli) -> None:
    run_cli("add", "1", "一", "-d", "2026-12-01")
    run_cli("add", "2", "二", "-d", "2026-12-02")
    run_cli("add", "3", "三", "-d", "2026-12-03")

    code, out, err = run_cli("list", "-n", "2")

    assert code == 0
    assert err == ""
    lines = out.splitlines()
    assert len(lines) == 3
    assert lines[1].split()[0] == "3"
    assert lines[2].split()[0] == "2"


def test_list_uses_custom_db(run_cli, tmp_path) -> None:
    db_path = tmp_path / "custom.db"
    run_cli("--db", str(db_path), "add", "6", "水")

    code, out, err = run_cli("--db", str(db_path), "list")

    assert code == 0
    assert err == ""
    assert "水" in out
    assert "6.00" in out


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5"])
def test_list_rejects_invalid_limit(run_cli, tmp_path, value) -> None:
    code, out, err = run_cli("list", "-n", value)

    assert code == 2
    assert out == ""
    assert err.startswith("错误：")
    assert "条数必须是正整数" in err
    assert not (tmp_path / "ledger.db").exists()
