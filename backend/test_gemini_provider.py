"""Regression tests for the Gemini provider defaults and screenshot payload."""
import base64
import os
import unittest
from unittest.mock import patch

import dsfgdl_ai
from dsfgdl_ai import AIError, _config, get_provider_diagnostics, critique_section


class GeminiProviderConfigTests(unittest.TestCase):
    def test_defaults_to_gemini_compatible_endpoint_and_model(self):
        with patch.dict(os.environ, {}, clear=True):
            diagnostics = get_provider_diagnostics()
        self.assertEqual(
            diagnostics["api_base_url"],
            "https://generativelanguage.googleapis.com/v1beta/openai",
        )
        self.assertEqual(diagnostics["model"], "gemini-helium")
        self.assertEqual(diagnostics["vision_model"], "gemini-helium")
        self.assertEqual(diagnostics["provider"], "Gemini API")
        self.assertFalse(diagnostics["api_key_configured"])

    def test_requires_gemini_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(AIError, "GEMINI_API_KEY"):
                _config()

    def test_reads_gemini_api_key_and_allows_model_override(self):
        env = {
            "GEMINI_API_KEY": "test-gemini-key",
            "DSFGDL_MODEL": "gemini-test-model",
        }
        with patch.dict(os.environ, env, clear=True):
            base, key, model = _config()
        self.assertEqual(base, "https://generativelanguage.googleapis.com/v1beta/openai")
        self.assertEqual(key, "test-gemini-key")
        self.assertEqual(model, "gemini-test-model")

    def test_critic_sends_inline_screenshot_data_url(self):
        screenshot = base64.b64encode(b"synthetic-image-bytes").decode("ascii")
        captured = {}

        def fake_chat(messages, *, model=None, response_format=None):
            captured["messages"] = messages
            captured["model"] = model
            return {
                "approved": False,
                "score": 50,
                "issues": ["Synthetic test issue"],
                "revision_instructions": ["Synthetic revision"],
            }

        with patch.dict(os.environ, {"DSFGDL_VISION_MODEL": "gemini-vision-test"}, clear=True):
            with patch.object(dsfgdl_ai, "_chat", side_effect=fake_chat):
                result = critique_section({
                    "screenshot_base64": screenshot,
                    "image_mime": "image/png",
                })

        user_content = captured["messages"][1]["content"]
        self.assertEqual(captured["model"], "gemini-vision-test")
        self.assertEqual(user_content[1]["type"], "image_url")
        self.assertEqual(
            user_content[1]["image_url"]["url"],
            f"data:image/png;base64,{screenshot}",
        )
        self.assertFalse(result["approved"])


if __name__ == "__main__":
    unittest.main()
