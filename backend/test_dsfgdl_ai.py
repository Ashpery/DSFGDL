import base64
import io
import json
import os
import unittest
import urllib.error
from unittest.mock import patch

from dsfgdl_ai import (
    AIError,
    _chat,
    _response_format_mode,
    _strip_json_fences,
    critique_section,
    design_section,
    get_provider_diagnostics,
    revise_section,
    validate_decoration_plan,
)
from style_profiles import normalize_style_mix


class DecorationValidationTests(unittest.TestCase):
    def test_valid_plan_is_normalized(self):
        result = validate_decoration_plan({
            "objects": [{"type": "glow", "x": 12, "y": 24, "color": "#aabbcc"}]
        })
        self.assertEqual(result["objects"][0]["color"], "#AABBCC")
        self.assertEqual(result["objects"][0]["opacity"], 1.0)
        self.assertFalse(result["objects"][0]["ldm"])

    def test_rejects_gameplay_type(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "portal", "x": 0, "y": 0}]})

    def test_rejects_out_of_range_coordinates(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": 100001, "y": 0}]})

    def test_rejects_non_array_objects(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": {}})

    def test_rejects_boolean_and_non_finite_numbers(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": True, "y": 0}]})
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": 0, "y": float("nan")}]})
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": 0, "y": 0, "scale": "bad"}]})
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": 0, "y": 0, "opacity": float("inf")}]})


class AIPipelineBehaviorTests(unittest.TestCase):
    def test_strip_json_fences(self):
        fenced = '```json\n{"objects": [], "notes": "ok"}\n```'
        self.assertEqual(_strip_json_fences(fenced), '{"objects": [], "notes": "ok"}')

    def test_design_section_validates_detail_and_density(self):
        with self.assertRaises(AIError):
            design_section({"detail": "ultra"})
        with self.assertRaises(AIError):
            design_section({"object_budget": True})

    def test_critique_handles_null_score_cleanly(self):
        png_b64 = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode("ascii")
        with patch("dsfgdl_ai._chat", return_value={
            "approved": False,
            "score": None,
            "issues": ["Needs stronger framing"],
            "revision_instructions": ["Add corner glow"],
        }):
            res = critique_section({"screenshot_base64": png_b64})
        self.assertFalse(res["approved"])
        self.assertEqual(res["score"], 0)

    def test_revise_omits_empty_bullet_when_feedback_empty(self):
        captured = {}

        def fake_chat(messages, *, model=None):
            captured["user"] = messages[1]["content"]
            return {"objects": [{"type": "glow", "x": 10, "y": 20}], "notes": "revised"}

        with patch("dsfgdl_ai._chat", side_effect=fake_chat):
            revise_section({
                "instructions": "Keep it clean",
                "decoration_plan": {"objects": []},
                "critique": {"approved": True, "issues": [], "revision_instructions": []},
            })
        user_content = captured["user"]
        if isinstance(user_content, list):
            user_text = next(part["text"] for part in user_content if part.get("type") == "text")
        else:
            user_text = user_content
        self.assertIn("Keep it clean", user_text)
        self.assertNotIn("Apply these AI Critic corrections", user_text)

    def test_response_format_modes_and_diagnostics(self):
        with patch.dict(os.environ, {"DSFGDL_RESPONSE_FORMAT": "auto", "DSFGDL_API_KEY": "sk-secret"}, clear=False):
            self.assertEqual(_response_format_mode(), "auto")
            diag = get_provider_diagnostics()
            self.assertTrue(diag["api_key_configured"])
            self.assertTrue(diag["response_format_valid"])
            self.assertEqual(diag["response_format"], "auto")
            self.assertNotIn("sk-secret", json.dumps(diag))

        with patch.dict(os.environ, {"DSFGDL_RESPONSE_FORMAT": "invalid_mode"}, clear=False):
            with self.assertRaises(AIError):
                _response_format_mode()
            diag_invalid = get_provider_diagnostics()
            self.assertFalse(diag_invalid["response_format_valid"])

    def test_chat_auto_retries_without_response_format_on_http_400(self):
        calls = []

        def fake_send(base, key, payload):
            calls.append(dict(payload))
            if "response_format" in payload:
                raise urllib.error.HTTPError(
                    base + "/chat/completions",
                    400,
                    "Bad Request",
                    hdrs=None,
                    fp=io.BytesIO(b'{"error":"response_format is not supported"}'),
                )
            return {"choices": [{"message": {"content": '{"objects": [], "notes": "ok"}'}}]}

        with patch.dict(
            os.environ,
            {"DSFGDL_API_KEY": "test-key", "DSFGDL_RESPONSE_FORMAT": "auto"},
            clear=False,
        ):
            with patch("dsfgdl_ai._send_chat_request", side_effect=fake_send):
                res = _chat([{"role": "user", "content": "hi"}])

        self.assertEqual(res["notes"], "ok")
        self.assertEqual(len(calls), 2)
        self.assertIn("response_format", calls[0])
        self.assertNotIn("response_format", calls[1])

    def test_chat_off_omits_response_format(self):
        calls = []

        def fake_send(base, key, payload):
            calls.append(dict(payload))
            return {"choices": [{"message": {"content": 'Here is the plan:\n{"objects": [], "notes": "clean"}'}}]}

        with patch.dict(
            os.environ,
            {"DSFGDL_API_KEY": "test-key", "DSFGDL_RESPONSE_FORMAT": "off"},
            clear=False,
        ):
            with patch("dsfgdl_ai._send_chat_request", side_effect=fake_send):
                res = _chat([{"role": "user", "content": "hi"}])

        self.assertEqual(res["notes"], "clean")
        self.assertNotIn("response_format", calls[0])


class StyleMixTests(unittest.TestCase):
    def test_normalizes_mix_to_one_hundred(self):
        result = normalize_style_mix({"Modern Glow": 60, "Artistic": 40})
        self.assertEqual(sum(result.values()), 100)
        self.assertEqual(result["Modern Glow"], 60)
        self.assertEqual(result["Artistic"], 40)

    def test_normalizes_arbitrary_weights(self):
        result = normalize_style_mix({
            "Modern Glow": 60, "Extreme Demon": 50, "Artistic": 75
        })
        self.assertEqual(sum(result.values()), 100)

    def test_rejects_unknown_style(self):
        with self.assertRaises(ValueError):
            normalize_style_mix({"Cyberpunk": 100})

    def test_rejects_negative_percentage(self):
        with self.assertRaises(ValueError):
            normalize_style_mix({"Modern Glow": -1})

    def test_rejects_zero_total(self):
        with self.assertRaises(ValueError):
            normalize_style_mix({"Modern Glow": 0, "Artistic": 0})


if __name__ == "__main__":
    unittest.main()
