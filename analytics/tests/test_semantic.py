import unittest
from unittest.mock import patch
from analytics.semantic import similarities,load_model
from analytics.llm import summarize

class OptionalModelsTests(unittest.TestCase):
    def test_disabled_semantic(self):
        with patch.dict("os.environ",{"FINSIGHT_EMBEDDING_MODEL_PATH":""}):
            load_model.cache_clear()
            self.assertIsNone(similarities("question",["document"]))
            load_model.cache_clear()
    def test_disabled_llm(self):
        with patch.dict("os.environ",{"FINSIGHT_LLM_API_KEY":""}):
            self.assertEqual(summarize("summary",[],"fallback"),"fallback")
