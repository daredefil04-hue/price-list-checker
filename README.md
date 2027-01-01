# Price List Checker

A small offline utility for sellers, suppliers and inventory managers who need to compare two price lists without overwriting either original. No account, API key, network connection or marketplace integration is required. The included examples are synthetic.

## Quick start

Python 3.10+ is required. CSV support uses only Python's standard library; optional XLSX support requires `openpyxl` (`python -m pip install openpyxl`).

```sh
python3 pricecheck.py example-old.csv example-new.csv --output demo-report
```

The new output directory contains `comparison.csv` (changes, new/removed SKUs, unchanged items, ambiguous rows) and `issues.csv` (missing SKUs, duplicate SKUs and invalid prices). Input row numbers make problems easy to locate. An existing output directory is never overwritten. Exit code 0 = comparison without input issues, 1 = report produced with input issues, 2 = failure. Duplicate or invalid rows are flagged, not silently merged.

Choose the actual column names in each list, optionally select an XLSX sheet, or use semicolon-separated CSV with comma decimals:

```sh
python3 pricecheck.py old.xlsx new.xlsx --old-sku Article --new-sku SKU --old-price Cost --new-price Price --output report
python3 pricecheck.py old.csv new.csv --delimiter ';' --decimal-mark ',' --output report2
```

Use the same currency in both sources; no conversion is performed. For XLSX, use numeric prices or cached formula values and store SKUs as text (to retain leading zeros). Thousands separators other than spaces are not supported. This tool does not change prices or publish listings. Review flagged records before using the results.

## Tests

```sh
python3 -m unittest discover -v
```

## По-русски

Утилита сверяет два прайса по артикулу и показывает изменения цен, добавленные и отсутствующие товары, дубликаты и ошибки. Работает локально; исходные файлы не меняются. Для Excel установите `openpyxl`. Названия столбцов можно указать в параметрах `--old-sku`, `--new-sku`, `--old-price` и `--new-price`. Файлы из примера не содержат реальных коммерческих данных.

## Feedback

Please report reproducible problems using small synthetic examples, not private product catalogs, credentials or customer information. This is an early version; improvements and testing feedback are welcome.

## Graphical interface (English / Russian)

Install Python with Tkinter support and the optional Excel dependency, then start the application:

```sh
python3 -m pip install openpyxl
python3 gui.py
```

1. Choose the old and new price lists. Select the worksheet for each Excel file.
2. Confirm the SKU and price columns (common column names are detected automatically). For CSV, choose a separator and decimal mark if necessary.
3. Choose a destination folder, then click **Compare and save**. Reports are saved to a new timestamped folder; originals remain unchanged. All comparison data stays on your computer.
4. Click **RU / EN** to switch language. The early desktop interface does not require any marketplace account and does not upload data or change listings.

На русском: выберите старый и новый прайсы, столбцы артикула и цены, папку для отчётов и нажмите «Сравнить и сохранить». Для запуска исходного кода нужен Python с Tkinter. Для локальной сборки macOS можно использовать `python3 -m pip install pyinstaller` и `python3 -m PyInstaller --windowed --onedir --name 'Price List Checker' gui.py`. The source runs on systems with Python and Tkinter; source testing and packaging have been performed on Apple Silicon macOS. This does not imply that any other operating system has been tested. No commercial data is included.
