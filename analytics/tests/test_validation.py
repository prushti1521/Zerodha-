import unittest
from analytics.pipeline import validate
class ValidationTests(unittest.TestCase):
    def test_valid(self):
        row=dict(transaction_id="1",account_id="2",date="2025-01-01",amount_cents="100",currency="CAD",channel="WEB",synthetic_fraud="0")
        self.assertEqual(validate(row,{2})[3],100)
        for key,value in [("amount_cents","-1"),("account_id","9"),("currency","USD"),("date","invalid")]:
            with self.assertRaises(ValueError):
                validate(dict(row,**{key:value}),{2})
