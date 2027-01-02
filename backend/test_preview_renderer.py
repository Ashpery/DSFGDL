from __future__ import annotations

import base64
import pathlib
import struct
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from preview_renderer import render_plan_png


class PreviewRendererTests(unittest.TestCase):
    def test_json_plan_renders_valid_png(self):
        encoded = render_plan_png(
            {"bounds": {"left": 0, "right": 900, "bottom": 0, "top": 300}},
            {"objects": [
                {"type": "block", "x": 120, "y": 80, "color": "#FF8844"},
                {"type": "spike", "x": 260, "y": 100, "color": "#FFFFFF"},
                {"type": "glow", "x": 410, "y": 150, "color": "#33AAFF"},
            ]},
        )
        raw = base64.b64decode(encoded, validate=True)
        self.assertTrue(raw.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))
        self.assertEqual(struct.unpack(">II", raw[16:24]), (960, 360))

    def test_rejects_missing_objects_array(self):
        with self.assertRaises(ValueError):
            render_plan_png({"bounds": {}}, {})


if __name__ == "__main__":
    unittest.main()
