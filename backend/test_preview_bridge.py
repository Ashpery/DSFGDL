"""Tests for the host-rendered screenshot -> Critic handoff."""
from __future__ import annotations

import base64
import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import server


class CriticPreviewBridgeTests(unittest.TestCase):
    def payload(self):
        return {
            "user_approved": True,
            "screenshot_base64": base64.b64encode(b"test-image-bytes").decode("ascii"),
            "image_mime": "image/png",
            "section": {"bounds": {"left": 0, "right": 900}},
            "decoration_plan": {"objects": []},
            "style_mix": {"Modern Glow": 100},
        }

    def test_forwards_real_preview_and_plan_to_critic(self):
        expected = {"approved": True, "score": 95, "issues": []}
        with patch.object(server, "critique_section", return_value=expected) as critic:
            result = server.handle_critic_preview(self.payload())
        self.assertEqual(result, expected)
        sent = critic.call_args.args[0]
        self.assertEqual(sent["image_mime"], "image/png")
        self.assertEqual(sent["screenshot_base64"], self.payload()["screenshot_base64"])
        self.assertEqual(sent["decoration_plan"], {"objects": []})

    def test_rejects_unapproved_preview(self):
        payload = self.payload()
        payload["user_approved"] = False
        with self.assertRaisesRegex(server.AIError, "explicit user approval"):
            server.handle_critic_preview(payload)

    def test_rejects_missing_screenshot(self):
        payload = self.payload()
        payload["screenshot_base64"] = ""
        with self.assertRaises(server.AIError):
            server.handle_critic_preview(payload)

    def test_rejects_invalid_base64(self):
        payload = self.payload()
        payload["screenshot_base64"] = "not base64!"
        with self.assertRaises(server.AIError):
            server.handle_critic_preview(payload)

    def test_rejects_unsupported_mime(self):
        payload = self.payload()
        payload["image_mime"] = "image/gif"
        with self.assertRaises(server.AIError):
            server.handle_critic_preview(payload)

    def test_rejects_missing_section_or_plan(self):
        for key in ("section", "decoration_plan"):
            payload = self.payload()
            payload[key] = None
            with self.subTest(key=key), self.assertRaises(server.AIError):
                server.handle_critic_preview(payload)

    def test_rejects_oversized_preview(self):
        payload = self.payload()
        payload["screenshot_base64"] = base64.b64encode(b"x" * (12 * 1024 * 1024 + 1)).decode("ascii")
        with self.assertRaises(server.AIError):
            server.handle_critic_preview(payload)


if __name__ == "__main__":
    unittest.main()
