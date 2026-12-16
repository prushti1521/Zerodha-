import csv
import tempfile
import unittest
from pathlib import Path
from analytics.generate import generate

class GeneratorTests(unittest.TestCase):
    def test_reproducibility_and_integrity(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for folder in (a,b):
                generate(folder,10,20,100,42)
            for name in ("customers.csv","accounts.csv","transactions.csv"):
                self.assertEqual((Path(a)/name).read_bytes(),(Path(b)/name).read_bytes())
            with (Path(a)/"transactions.csv").open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),100)
            self.assertEqual(len({r["transaction_id"] for r in rows}),100)
            self.assertTrue(all(1<=int(r["account_id"])<=20 and int(r["amount_cents"])>0 for r in rows))

if __name__ == "__main__":
    unittest.main()
