import os
import tempfile
import unittest
from analytics.generate import generate
from analytics.pipeline import load
from analytics.api import query
@unittest.skipUnless(os.getenv("ANALYTICS_TEST_DATABASE_URL"),"Requires isolated test database")
class Integration(unittest.TestCase):
    def test_reload(self):
        dsn=os.environ["ANALYTICS_TEST_DATABASE_URL"]
        os.environ["ANALYTICS_DATABASE_URL"]=dsn
        with tempfile.TemporaryDirectory() as folder:
            generate(folder,10,20,100)
            self.assertEqual(load(folder,dsn)["accepted"],100)
            self.assertEqual(load(folder,dsn)["accepted"],100)
            self.assertEqual(query("summary")[0]["transactions"],100)
