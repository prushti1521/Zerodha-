import unittest
from unittest.mock import patch
from analytics.assistant import answer
class AssistantTests(unittest.TestCase):
    @patch("analytics.assistant.query",return_value=[])
    def test_routing(self,query):
        for term,metric in [("monthly","monthly"),("regional province","regions"),("total volume","summary"),("data quality","quality")]:
            for i in range(25):
                answer(f"Show {term} report {i}")
                query.assert_called_with(metric)
    @patch("analytics.assistant.query")
    def test_block(self,query):
        answer("drop table")
        query.assert_not_called()

    @patch("analytics.assistant.query",return_value=[{"transactions":42}])
    def test_grounding(self,query):
        result=answer("overall transaction count")
        self.assertEqual(result["source"],"analytics.summary")
        self.assertEqual(result["rows"],[{"transactions":42}])
        self.assertEqual(result["citations"][0]["id"],"summary")
        query.assert_called_once_with("summary")
    @patch("analytics.assistant.query")
    def test_unsupported(self,query):
        for question in ["xyzzy","drop table orders","grant access","revoke access","truncate holdings"]:
            self.assertNotIn("rows",answer(question))
        query.assert_not_called()
