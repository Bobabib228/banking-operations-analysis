"""Отчёты и декоратор сохранения результата."""
import logging
from functools import wraps
from pathlib import Path

import pandas as pd

from .utils import CATEGORY, payment_amounts, transaction_dates

logger = logging.getLogger(__name__)


def save_report(function=None, *, filename: str | Path | None = None):
    def decorate(report):
        @wraps(report)
        def wrapper(*args, **kwargs):
            result = report(*args, **kwargs)
            path = Path(filename or f"reports/{report.__name__}.xlsx")
            path.parent.mkdir(parents=True, exist_ok=True)
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                result.to_excel(writer, sheet_name="Траты", index=False)
                for row in writer.sheets["Траты"].iter_rows():
                    for cell in row:
                        if cell.data_type in {"f", "e"}:
                            cell.data_type = "s"
            logger.info("Отчёт сохранён: %s", path)
            return result
        return wrapper
    return decorate if function is None else decorate(function)


def category_expenses(
    transactions: pd.DataFrame, category: str, date: str | None = None,
) -> pd.DataFrame:
    end = pd.Timestamp(date).normalize() if date is not None else pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(months=3)
    dates = transaction_dates(transactions)
    categories = transactions[CATEGORY].astype("string").str.strip().str.casefold()
    mask = (
        dates.ge(start)
        & dates.lt(end + pd.Timedelta(days=1))
        & categories.eq(category.strip().casefold())
        & payment_amounts(transactions).lt(0)
    )
    return transactions.loc[mask].copy()


spending_by_category = save_report(category_expenses, filename="reports/spending_by_category.xlsx")
