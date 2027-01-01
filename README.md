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
