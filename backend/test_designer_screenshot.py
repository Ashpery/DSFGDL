"""Tests for Designer screenshot-only visual inspection."""
import base64
import os
import unittest
from unittest.mock import patch

import dsfgdl_ai
from dsfgdl_ai import (AIError, inspect_designer_screenshot, critique_decoration_plan, run_designer_critic_cycle, chat_with_designer)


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


class DesignerCriticCycleTests(unittest.TestCase):
    def test_critic_reviews_plan_and_returns_actionable_feedback(self):
        plan = {"objects": [{"type": "block", "x": 10, "y": 20}], "notes": "A clean base pass."}
        with patch.object(dsfgdl_ai, "_chat", return_value={
            "approved": False,
            "score": 72,
            "issues": ["The plan has little visual variety."],
            "revision_instructions": ["Add restrained edge accents and background depth."],
        }):
            result = critique_decoration_plan({
                "section": {"bounds": {"left": 0, "right": 100}},
                "decoration_plan": plan,
            })
        self.assertFalse(result["approved"])
        self.assertEqual(result["score"], 72)
        self.assertTrue(result["revision_instructions"])

    def test_designer_critic_cycle_revises_then_returns_dialogue(self):
        first_plan = {"objects": [{"type": "block", "x": 10, "y": 20}], "notes": "Initial pass."}
        revised_plan = {"objects": [
            {"type": "block", "x": 10, "y": 20},
            {"type": "glow", "x": 10, "y": 22, "ldm": True},
        ], "notes": "Added restrained accents after Critic feedback."}
        responses = [
            first_plan,
            {
                "approved": False, "score": 68,
                "issues": ["The composition is too plain."],
                "revision_instructions": ["Add a small amount of visual depth."],
            },
            revised_plan,
            {
                "approved": True, "score": 91,
                "issues": [],
                "revision_instructions": [],
            },
        ]
        with patch.object(dsfgdl_ai, "_chat", side_effect=responses) as mocked:
            result = run_designer_critic_cycle({
                "section": {"bounds": {"left": 0, "right": 100}},
                "style_mix": {"Modern Glow": 100},
                "object_budget": 20,
                "instructions": "Keep the gameplay readable.",
            })
        self.assertEqual(mocked.call_count, 4)
        self.assertEqual(result["review_rounds"], 2)
        self.assertTrue(result["critique"]["approved"])
        self.assertEqual(result["plan"]["notes"], "Added restrained accents after Critic feedback.")
        self.assertEqual([line["speaker"] for line in result["dialogue"]],
                         ["Designer", "Critic", "Designer", "Critic"])




class DesignerChatTests(unittest.TestCase):
    def test_chat_keeps_recent_dialogue_and_returns_reply(self):
        captured = {}
        def fake_chat(messages):
            captured["messages"] = messages
            return {"reply": "Use a restrained outline and keep the gameplay readable."}
        with patch.object(dsfgdl_ai, "_chat", side_effect=fake_chat):
            result = chat_with_designer({
                "message": "How should I decorate this block?",
                "history": [
                    {"role": "user", "content": "I want Modern Glow."},
                    {"role": "assistant", "content": "We can keep the glow restrained."},
                ],
            })
        self.assertIn("restrained outline", result["reply"])
        self.assertEqual(captured["messages"][-2]["role"], "assistant")
        self.assertEqual(captured["messages"][-1]["role"], "user")

    def test_chat_rejects_empty_message(self):
        with self.assertRaisesRegex(AIError, "non-empty message"):
            chat_with_designer({"message": "  "})



if __name__ == "__main__":
    unittest.main()
