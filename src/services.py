"""Сервисы поиска по транзакциям."""
import pandas as pd

from .utils import CATEGORY, DESCRIPTION


def simple_search(query: str, transactions: pd.DataFrame) -> str:
    needle = query.strip().casefold()
    if not needle:
        return "[]"
    category = transactions[CATEGORY].astype("string").str.casefold()
    description = transactions[DESCRIPTION].astype("string").str.casefold()
    matches = category.str.contains(needle, regex=False, na=False)
    matches |= description.str.contains(needle, regex=False, na=False)
    return transactions.loc[matches].to_json(orient="records", force_ascii=False, date_format="iso")
