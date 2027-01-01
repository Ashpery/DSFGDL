"""Tests for Designer screenshot-only visual inspection."""
import base64
import os
import unittest
from unittest.mock import patch

import dsfgdl_ai
from dsfgdl_ai import AIError, inspect_designer_screenshot


class DesignerScreenshotInspectionTests(unittest.TestCase):
    def test_screenshot_is_sent_as_image_and_returns_findings(self):
        image = base64.b64encode(b"synthetic-png-bytes").decode("ascii")
        captured = {}

        def fake_chat(messages, *, model=None, response_format=None):
            captured["messages"] = messages
            captured["model"] = model
            return {
                "summary": "The section is readable but incomplete.",
                "issues": [{
                    "severity": "major",
                    "area": "main blocks",
                    "problem": "Several blocks appear undecorated.",
                    "suggested_fix": "Add consistent outlines and restrained accents.",
                }],
                "strengths": ["Gameplay remains visually readable."],
            }

        with patch.dict(os.environ, {"DSFGDL_VISION_MODEL": "gemini-vision-test"}, clear=True):
            with patch.object(dsfgdl_ai, "_chat", side_effect=fake_chat):
                result = inspect_designer_screenshot({
                    "screenshot_base64": image,
                    "image_mime": "image/png",
                })

        content = captured["messages"][1]["content"]
        self.assertEqual(captured["model"], "gemini-vision-test")
        self.assertEqual(content[1]["type"], "image_url")
        self.assertEqual(content[1]["image_url"]["url"], f"data:image/png;base64,{image}")
        self.assertEqual(result["issues"][0]["severity"], "major")

    def test_missing_screenshot_is_rejected(self):
        with self.assertRaisesRegex(AIError, "screenshot_base64"):
            inspect_designer_screenshot({})

    def test_invalid_base64_is_rejected(self):
        with self.assertRaisesRegex(AIError, "valid base64"):
            inspect_designer_screenshot({"screenshot_base64": "not base64!"})


if __name__ == "__main__":
    unittest.main()
