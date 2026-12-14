# Анализ банковских операций

Курсовая работа Skypro. Выбранные задачи: JSON для «Главной», простой поиск и Excel-отчёт «Траты по категории».

## Запуск

В PowerShell из корня проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Скачайте учебный Excel из [материалов Skypro](https://my.sky.pro/student-cabinet/stream-module/35102/course-final-work/materials) и укажите его путь через `--file`. Поддерживаются `.xls` и `.xlsx`. Валюты и тикеры задаются в `user_settings.json`. Курсы в рублях запрашиваются у [Банка России](https://www.cbr.ru/development/SXML/), котировки в долларах — у [Finnhub](https://api.finnhub.io/docs/api#quote). Для Finnhub укажите свой `FINNHUB_API_KEY` в `.env`. Если источник недоступен, приложение пишет предупреждение и возвращает доступные данные.

```powershell
.\.venv\Scripts\python.exe -m src.main --file data/operations.xlsx home "2021-12-31 23:59:59"
.\.venv\Scripts\python.exe -m src.main --file data/operations.xlsx search "супермаркеты"
.\.venv\Scripts\python.exe -m src.main --file data/operations.xlsx report "Супермаркеты" --date 2021-12-31 --output reports/groceries.xlsx
.\.venv\Scripts\python.exe -m pytest --cov=src
```

«Главная» использует успешные операции с первого числа месяца по заданное время, сортирует топ по сумме платежа и считает 1% кешбэка от расходов по карте. Поиск ищет подстроку в категории или описании без учёта регистра. Отчёт включает только расходы заданной категории за последние три календарных месяца, включая указанную дату. Если дата не указана, берётся текущая. Excel-файлы, отчёты и ключи остаются локальными.

