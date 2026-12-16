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
