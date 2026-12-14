"""Курсы Банка России и биржевые котировки Finnhub."""
import logging
import math
from xml.etree import ElementTree

import requests

logger = logging.getLogger(__name__)


def currency_rates(currencies: list[str]) -> list[dict]:
    if not currencies:
        return []
    rates = {"RUB": 1.0}
    if set(currencies) - rates.keys():
        try:
            response = requests.get("https://www.cbr.ru/scripts/XML_daily.asp", timeout=10)
            response.raise_for_status()
            for item in ElementTree.fromstring(response.content).findall("Valute"):
                code = item.findtext("CharCode", "")
                value = float(item.findtext("Value", "").replace(",", "."))
                nominal = int(item.findtext("Nominal", "1"))
                rates[code] = round(value / nominal, 4)
        except (requests.RequestException, ElementTree.ParseError, ValueError, ZeroDivisionError):
            logger.warning("Курсы Банка России недоступны")
    for code in currencies:
        if code not in rates:
            logger.warning("Курс %s не получен", code)
    return [{"currency": code, "rate": rates[code]} for code in currencies if code in rates]


def stock_prices(symbols: list[str], api_key: str) -> list[dict]:
    if symbols and not api_key:
        logger.warning("Укажите FINNHUB_API_KEY для загрузки котировок")
        return []
    prices = []
    for symbol in symbols:
        try:
            response = requests.get(
                "https://finnhub.io/api/v1/quote",
                params={"symbol": symbol},
                headers={"X-Finnhub-Token": api_key},
                timeout=10,
            )
            response.raise_for_status()
            price = float(response.json()["c"])
            if not math.isfinite(price) or price <= 0:
                raise ValueError("Invalid quote")
        except (requests.RequestException, KeyError, TypeError, ValueError):
            logger.warning("Котировка %s не получена", symbol)
            continue
        prices.append({"stock": symbol, "price": price})
    return prices
