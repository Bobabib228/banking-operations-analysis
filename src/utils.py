"""Чтение банковской выгрузки и нормализация полей."""
from pathlib import Path

import pandas as pd

DATE = "Дата операции"
AMOUNT = "Сумма платежа"
CATEGORY = "Категория"
DESCRIPTION = "Описание"
CARD = "Номер карты"


def read_transactions(path: str | Path) -> pd.DataFrame:
    frame = pd.read_excel(path, dtype={CARD: "string"})
    frame.columns = frame.columns.str.strip()
    missing = {DATE, AMOUNT, CATEGORY, DESCRIPTION, CARD} - set(frame.columns)
    if missing:
        raise ValueError(f"В файле отсутствуют столбцы: {', '.join(sorted(missing))}")
    if "Статус" in frame:
        frame = frame.loc[frame["Статус"].astype("string").str.strip().str.upper().eq("OK")]
    return frame.reset_index(drop=True)


def transaction_dates(frame: pd.DataFrame) -> pd.Series:
    result = pd.to_datetime(frame[DATE], format="mixed", dayfirst=True, errors="coerce")
    iso = frame[DATE].astype("string").str.match(r"^\d{4}-\d{2}-\d{2}", na=False)
    result.loc[iso] = pd.to_datetime(frame.loc[iso, DATE], format="ISO8601", errors="coerce")
    return result


def payment_amounts(frame: pd.DataFrame) -> pd.Series:
    values = frame[AMOUNT].astype("string").str.replace(r"\s+", "", regex=True)
    return pd.to_numeric(values.str.replace(",", ".", regex=False), errors="coerce")
