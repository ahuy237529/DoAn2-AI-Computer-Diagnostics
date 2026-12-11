import os
from unittest.mock import patch
from django.test import SimpleTestCase
from .provider import config, timeout_seconds, BackendUnavailable
from .retrieval import fitted_index


class OptimizationTests(SimpleTestCase):
    def test_default_model(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(config()[:2], ("ollama", "qwen2.5:7b"))
            self.assertEqual(timeout_seconds(), 180)

    def test_explicit_light_model(self):
        with patch.dict(os.environ, {"DOAN2_CHAT_MODEL": "qwen2.5:3b"}):
            self.assertEqual(config()[1], "qwen2.5:3b")

    def test_bad_timeout(self):
        with patch.dict(os.environ, {"DOAN2_OLLAMA_TIMEOUT": "0"}):
            with self.assertRaises(BackendUnavailable):
                timeout_seconds()

    def test_index_cache_and_invalidation(self):
        fitted_index.cache_clear()
        a = ("màn hình đen", "lỗi mạng wifi")
        self.assertIs(fitted_index(a), fitted_index(a))
        self.assertIsNot(fitted_index(a), fitted_index(a + ("lỗi nguồn",)))
        fitted_index.cache_clear()
