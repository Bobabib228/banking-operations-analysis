"""Подготовка JSON для страницы «Главная»."""
from datetime import datetime
import json

import pandas as pd

from .utils import CARD, CATEGORY, DESCRIPTION, payment_amounts, transaction_dates


def greeting(hour: int) -> str:
    if 6 <= hour < 12:
        return "Доброе утро"
    if 12 <= hour < 18:
        return "Добрый день"
    if 18 <= hour < 23:
        return "Добрый вечер"
    return "Доброй ночи"


def home_page(
    date_time: str,
    transactions: pd.DataFrame,
    currency_rates: list[dict],
    stock_prices: list[dict],
) -> str:
    end = datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S")
    start = end.replace(day=1, hour=0, minute=0, second=0)
    dates = transaction_dates(transactions)
    amounts = payment_amounts(transactions)
    in_period = dates.between(start, end) & amounts.notna()
    rows = transactions.loc[in_period].copy()
    rows["date"] = dates.loc[in_period].dt.strftime("%d.%m.%Y")
    rows["amount"] = amounts.loc[in_period].astype(float)
    rows["last_digits"] = rows[CARD].astype("string").str.extract(r"(\d{4})\s*$", expand=False)
    expenses = rows.loc[rows["amount"] < 0].groupby("last_digits")["amount"].sum()
    cards = []
    for digits in sorted(rows["last_digits"].dropna().unique()):
        total = abs(float(expenses.get(digits, 0)))
        cards.append({"last_digits": digits, "total_spent": round(total, 2), "cashback": round(total / 100, 2)})
    top = rows.nlargest(5, "amount")[["date", "amount", CATEGORY, DESCRIPTION]].rename(
        columns={CATEGORY: "category", DESCRIPTION: "description"}
    )
    top[["category", "description"]] = top[["category", "description"]].fillna("")
    return json.dumps(
        {
            "greeting": greeting(end.hour),
            "cards": cards,
            "top_transactions": top.to_dict("records"),
            "currency_rates": currency_rates,
            "stock_prices": stock_prices,
        },
        ensure_ascii=False,
        allow_nan=False,
        indent=2,
    )
