import csv
import tempfile
import unittest
from pathlib import Path
from pricecheck import main
try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

@unittest.skipIf(Workbook is None, 'optional XLSX dependency not installed')
class ExcelTests(unittest.TestCase):
    def test_excel_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for name, price in [('old', 12.5), ('new', 14.5)]:
                w = Workbook(); s = w.active; s.title = 'Catalog'
                s.append(['Article', 'Cost']); s.append(['0001', price]); w.save(p/(name+'.xlsx'))
            args = [str(p/'old.xlsx'), str(p/'new.xlsx'), '--old-sku', 'Article', '--new-sku', 'Article', '--old-price', 'Cost', '--new-price', 'Cost', '--old-sheet', 'Catalog', '--new-sheet', 'Catalog', '--output', str(p/'out')]
            self.assertEqual(main(args), 0)
            with (p/'out/comparison.csv').open(encoding='utf-8-sig') as f:
                r = next(csv.DictReader(f))
            self.assertEqual(r['sku'], '0001')
            self.assertEqual(r['delta'], '2.0')
