import json
import sys
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from src.market import currency_rates, stock_prices
from src.main import main
from src.reports import category_expenses, save_report, spending_by_category
from src.services import simple_search
from src.utils import AMOUNT, CARD, CATEGORY, DATE, DESCRIPTION, read_transactions
from src.views import greeting, home_page


@pytest.fixture
def transactions():
    return pd.DataFrame(
        [
            ("30.09.2021 00:00:00", -600, "Продукты", "Рынок", "*0123", "OK"),
            ("01.12.2021 11:00:00", -1262, "Продукты", "Лента", "*0123", "OK"),
            ("2021-12-03 15:00:00", "1 000,50", "Переводы", "Возврат", "*0123", "OK"),
            ("2021-12-31 16:00:00", -400, "Кафе", "Кафе [центр]", "*5678", "OK"),
            ("31.12.2021 20:00:00", -100, "Продукты", "=1+2", "*0123", "OK"),
            ("01.01.2022 10:00:00", -90, "Продукты", None, "*0123", "OK"),
        ],
        columns=[DATE, AMOUNT, CATEGORY, DESCRIPTION, CARD, "Статус"],
    )


@pytest.mark.parametrize(
    ("hour", "expected"),
    [(5, "Доброй ночи"), (6, "Доброе утро"), (12, "Добрый день"),
     (18, "Добрый вечер"), (22, "Добрый вечер"), (23, "Доброй ночи")],
)
def test_greeting(hour, expected):
    assert greeting(hour) == expected


def test_home_filters_month_and_calculates_cards(transactions):
    quotes = [{"stock": "AAPL", "price": 160.0}]
    rates = [{"currency": "USD", "rate": 88.0}]
    data = json.loads(home_page("2021-12-31 18:00:00", transactions, rates, quotes))
    assert data["cards"] == [
        {"last_digits": "0123", "total_spent": 1262.0, "cashback": 12.62},
        {"last_digits": "5678", "total_spent": 400.0, "cashback": 4.0},
    ]
    assert [row["amount"] for row in data["top_transactions"]] == [1000.5, -400.0, -1262.0]
    assert data["top_transactions"][0]["date"] == "03.12.2021"
    assert (data["currency_rates"], data["stock_prices"]) == (rates, quotes)


def test_search_checks_both_fields_and_treats_query_as_literal(transactions):
    assert len(json.loads(simple_search("пРОДУКТ", transactions))) == 4
    assert json.loads(simple_search("[ЦЕНТР]", transactions))[0][DESCRIPTION] == "Кафе [центр]"
    assert simple_search("", transactions) == "[]"


def test_report_checks_period_and_writes_excel_without_formula(transactions, tmp_path, monkeypatch):
    from openpyxl import load_workbook

    path = tmp_path / "report.xlsx"
    result = save_report(filename=path)(category_expenses)(transactions, "Продукты", "2021-12-31")
    assert list(result[AMOUNT]) == [-600, -1262, -100]
    workbook = load_workbook(path)
    assert workbook.active["D4"].data_type == "s"
    assert workbook.active["D4"].value == "=1+2"
    workbook.close()
    monkeypatch.chdir(tmp_path)
    spending_by_category(transactions, "Продукты", "2021-12-31")
    assert (tmp_path / "reports" / "spending_by_category.xlsx").is_file()
    save_report(category_expenses)(transactions, "Продукты", "2021-12-31")
    assert (tmp_path / "reports" / "category_expenses.xlsx").is_file()


def test_read_excel_filters_rejected_operations(transactions, tmp_path):
    transactions.loc[0, "Статус"] = "FAILED"
    path = tmp_path / "bank.xlsx"
    transactions.to_excel(path, index=False)
    assert read_transactions(path)[CARD].iloc[0] == "*0123"
    assert len(read_transactions(path)) == 5


def test_market_rates_and_prices():
    quote = Mock()
    quote.json.return_value = {"c": 160}
    exchange = Mock(content=b"<ValCurs><Valute><CharCode>JPY</CharCode><Nominal>100</Nominal><Value>62,25</Value></Valute></ValCurs>")
    with patch("src.market.requests.get", side_effect=[exchange, quote, requests.Timeout]):
        assert currency_rates(["JPY", "RUB"]) == [{"currency": "JPY", "rate": 0.6225}, {"currency": "RUB", "rate": 1.0}]
        assert stock_prices(["AAPL", "MSFT"], "test-key") == [{"stock": "AAPL", "price": 160.0}]
    assert stock_prices(["AAPL"], "") == []


@pytest.mark.parametrize("command", ["home", "search", "report"])
def test_cli_runs_with_excel(command, transactions, tmp_path, monkeypatch, capsys):
    source = tmp_path / "operations.xlsx"
    transactions.to_excel(source, index=False)
    options = {
        "home": ["2021-12-31 18:00:00", "--settings", str(tmp_path / "settings.json")],
        "search": ["Лента"],
        "report": ["Продукты", "--date", "2021-12-31", "--output", str(tmp_path / "report.xlsx")],
    }
    (tmp_path / "settings.json").write_text(
        '{"user_currencies":["RUB"],"user_stocks":[]}', encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["main", "--file", str(source), command, *options[command]])
    main()
    result = json.loads(capsys.readouterr().out)
    assert result
    if command == "report":
        assert (tmp_path / "report.xlsx").is_file()
