import csv
import tempfile
import unittest
from pathlib import Path
try:
    from gui import compare_files, get_headers, choose_default
except ImportError:
    compare_files = None

@unittest.skipIf(compare_files is None, 'Tkinter not installed')
class GuiTests(unittest.TestCase):
    def test_compare_and_save(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); a = p/'old.csv'; b = p/'new.csv'; output=p/'output'
            a.write_text('SKU;price\n001;1,50\n002;2,00\n', encoding='utf-8')
            b.write_text('Article;Cost\n001;2,50\n003;5,00\n',encoding='utf-8')
            originals=(a.read_bytes(),b.read_bytes())
            self.assertEqual(get_headers(a, None, ';'), ['SKU','price'])
            self.assertEqual(choose_default(get_headers(a,None,';'), ['Price']), 'price')
            counts, issues=compare_files(a,b,'SKU','Article','price','Cost',output,delimiter=';',decimal_mark=',')
            self.assertEqual(dict(counts), {'price_changed':1,'removed':1,'added':1})
            self.assertEqual(issues,0)
            with (output/'comparison.csv').open(encoding='utf-8-sig') as f:
                self.assertEqual(next(csv.DictReader(f))['delta'],'1.00')
            self.assertEqual(originals,(a.read_bytes(),b.read_bytes()))
            with self.assertRaises(FileExistsError): compare_files(a,b,'SKU','Article','price','Cost',output,delimiter=';',decimal_mark=',')
