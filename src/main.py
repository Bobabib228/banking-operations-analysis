"""Командный интерфейс курсового проекта."""
import argparse
import json
import logging
import os
from pathlib import Path
import sys

from dotenv import load_dotenv

from .market import currency_rates, stock_prices
from .reports import category_expenses, save_report, spending_by_category
from .services import simple_search
from .utils import read_transactions
from .views import home_page

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Анализ банковских операций")
    parser.add_argument("--file", type=Path, required=True, help="Путь к .xls или .xlsx")
    commands = parser.add_subparsers(dest="command", required=True)
    home = commands.add_parser("home", help="JSON для главной страницы")
    home.add_argument("date_time")
    home.add_argument("--settings", type=Path, default=ROOT / "user_settings.json")
    search = commands.add_parser("search", help="Поиск по категории и описанию")
    search.add_argument("query")
    report = commands.add_parser("report", help="Отчёт Excel о тратах по категории")
    report.add_argument("category")
    report.add_argument("--date")
    report.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        transactions = read_transactions(args.file)
        if args.command == "home":
            settings = json.loads(args.settings.read_text(encoding="utf-8"))
            print(home_page(
                args.date_time,
                transactions,
                currency_rates(settings["user_currencies"]),
                stock_prices(settings["user_stocks"], os.getenv("FINNHUB_API_KEY", "")),
            ))
        elif args.command == "search":
            print(simple_search(args.query, transactions))
        else:
            report_function = spending_by_category
            if args.output is not None:
                report_function = save_report(filename=args.output)(category_expenses)
            result = report_function(transactions, args.category, args.date)
            print(result.to_json(orient="records", force_ascii=False, date_format="iso"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
