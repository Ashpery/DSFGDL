import base64
import unittest
from unittest.mock import patch

from gd_level import import_raw_k4
from decoration_pipeline import PipelineError, run_decoration_pipeline


class DecorationPipelineTests(unittest.TestCase):
    def _level(self):
        return import_raw_k4(
            "kS38,1_0_2_0_3_0_6_1000;"
            "1,1,2,100,3,15,57,1;"
            "1,8,2,200,3,15,57,2;"
            "1,1,2,1100,3,45,57,3;",
            name="Pipeline Test",
        )

    def test_runs_design_render_critic_and_exports_separate_copy(self):
        level = self._level()
        original = list(level.raw_objects)
        events = []
        render_calls = []

        def fake_render(section, plan):
            render_calls.append((section, plan))
            return {
                "screenshot_base64": base64.b64encode(b"rendered-preview").decode("ascii"),
                "image_mime": "image/png",
            }

        plan = {"objects": [{"type": "glow", "x": 100, "y": 100, "color": "#44AAFF"}], "notes": "test"}
        critique = {"approved": True, "score": 92, "issues": [], "revision_instructions": []}
        with patch("decoration_pipeline.design_section", return_value=plan), patch(
            "decoration_pipeline.critique_section", return_value=critique
        ):
            result = run_decoration_pipeline(
                level,
                render_preview=fake_render,
                object_budget=100,
                section_width=1500,
                progress=events.append,
            )

        self.assertEqual(level.raw_objects, original)
        self.assertEqual(result["stats"]["original_object_count"], len(original))
        self.assertEqual(result["stats"]["added_object_count"], len(result["sections"]))
        self.assertEqual(len(render_calls), len(result["sections"]))
        self.assertEqual(result["sections"][0]["score"], 92)
        self.assertEqual(events[-1]["stage"], "exported")
        self.assertTrue(result["level_base64"])

    def test_retries_rejected_section_with_fresh_preview(self):
        level = self._level()
        previews = []
        first = {"objects": [{"type": "glow", "x": 100, "y": 100}], "notes": "first"}
        revised = {"objects": [{"type": "block", "x": 120, "y": 100}], "notes": "revised"}
        critiques = [
            {"approved": False, "score": 55, "issues": ["Weak framing"], "revision_instructions": ["Strengthen framing"]},
            {"approved": True, "score": 90, "issues": [], "revision_instructions": []},
        ]

        def fake_render(section, plan):
            previews.append(plan)
            return {"screenshot_base64": base64.b64encode(b"fresh").decode("ascii")}

        with patch("decoration_pipeline.design_section", return_value=first), patch(
            "decoration_pipeline.critique_section", side_effect=critiques
        ), patch("decoration_pipeline.revise_section", return_value=revised) as revise:
            result = run_decoration_pipeline(
                level, render_preview=fake_render, max_revisions=1, section_width=1500
            )

        self.assertEqual(len(previews), 2)
        self.assertIs(previews[0], first)
        self.assertIs(previews[1], revised)
        revise.assert_called_once()
        self.assertTrue(all(item["approved"] for item in result["sections"]))

    def test_rejects_missing_renderer_and_bad_revision_limit(self):
        level = self._level()
        with self.assertRaises(PipelineError):
            run_decoration_pipeline(level, render_preview=None)
        with self.assertRaises(PipelineError):
            run_decoration_pipeline(level, render_preview=lambda *_: {}, max_revisions=99)

    def test_fails_if_renderer_does_not_supply_real_image_data(self):
        level = self._level()
        with patch("decoration_pipeline.design_section", return_value={"objects": []}):
            with self.assertRaisesRegex(PipelineError, "screenshot_base64"):
                run_decoration_pipeline(level, render_preview=lambda *_: {}, section_width=1500)

    def test_rejects_designer_over_budget(self):
        level = self._level()
        too_many = {"objects": [{"type": "glow", "x": 1, "y": 1}] * 3}
        with patch("decoration_pipeline.design_section", return_value=too_many):
            with self.assertRaisesRegex(PipelineError, "exceeded the section object budget"):
                run_decoration_pipeline(
                    level,
                    render_preview=lambda *_: {"screenshot_base64": base64.b64encode(b"x").decode("ascii")},
                    object_budget=2,
                    section_width=1500,
                )


if __name__ == "__main__":
    unittest.main()
