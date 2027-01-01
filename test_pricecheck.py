import csv
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from pricecheck import price, compare, read_list, main, safe

class PriceCheckTests(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(price('1 200,50', ','), Decimal('1200.50'))
        for v in ('', '-1', 'NaN', 'Infinity', 'bad'):
            with self.assertRaises(ValueError):
                price(v, '.')

    def test_safe(self):
        self.assertEqual(safe('=1+1'), "'=1+1")
        self.assertEqual(safe(Decimal('-5')), Decimal('-5'))

    def test_comparison_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d); a = p/'a.csv'; b = p/'b.csv'; out = p/'report'
            a.write_text('SKU,Price\n001,10\n002,20\n003,30\nD,1\nD,2\n', encoding='utf-8')
            b.write_text('SKU,Price\n001,12\n002,20\n004,40\nD,3\n,9\nBAD,nope\n', encoding='utf-8')
            source = (a.read_bytes(), b.read_bytes())
            self.assertEqual(main([str(a),str(b),'--output',str(out)]), 1)
            with (out/'comparison.csv').open(encoding='utf-8-sig') as f:
                r = {x['sku']: x for x in csv.DictReader(f)}
            self.assertEqual(r['001']['delta'], '2')
            self.assertEqual(r['001']['status'], 'price_changed')
            self.assertEqual(r['002']['status'], 'unchanged')
            self.assertEqual(r['003']['status'], 'removed')
            self.assertEqual(r['004']['status'], 'added')
            self.assertEqual(r['D']['status'], 'needs_review')
            self.assertEqual(r['BAD']['status'], 'needs_review')
            self.assertEqual(main([str(a),str(b),'--output',str(out)]), 2)
            self.assertEqual(source,(a.read_bytes(),b.read_bytes()))

    def test_headers(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'a.csv'; p.write_text('SKU,SKU,Price\nA,A,1\n')
            with self.assertRaises(ValueError): read_list(p,'SKU','Price',None,',','.')

if __name__ == '__main__': unittest.main()
