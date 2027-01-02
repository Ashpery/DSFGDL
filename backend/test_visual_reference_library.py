import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from visual_reference_library import retrieve_visual_references


class VisualReferenceLibraryTests(unittest.TestCase):
    def test_empty_library_returns_no_fabricated_references(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"DSFGDL_VRL_DIR": tmp}):
            Path(tmp, "references.json").write_text("[]", encoding="utf-8")
            self.assertEqual(retrieve_visual_references(style_mix={"Modern Glow": 100}), [])

    def test_real_image_is_ranked_and_returned_as_data_url(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"DSFGDL_VRL_DIR": tmp}):
            root = Path(tmp)
            (root / "images").mkdir()
            (root / "images" / "glow.png").write_bytes(b"real-image-bytes")
            (root / "references.json").write_text(json.dumps([{
                "id": "sample-real-reference",
                "file": "images/glow.png",
                "styles": ["Modern Glow"],
                "tags": ["glow", "platform"],
                "description": "A real captured GD platform example."
            }]), encoding="utf-8")
            result = retrieve_visual_references(style_mix={"Modern Glow": 100}, instructions="glow platform")
            self.assertEqual(len(result), 1)
            self.assertTrue(result[0]["data_url"].startswith("data:image/png;base64,"))
            self.assertEqual(result[0]["reference_id"], "sample-real-reference")

    def test_path_traversal_and_missing_images_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"DSFGDL_VRL_DIR": tmp}):
            Path(tmp, "references.json").write_text(json.dumps([
                {"id": "escape", "file": "../outside.png", "styles": ["Modern Glow"], "tags": ["glow"]},
                {"id": "missing", "file": "images/missing.png", "styles": ["Modern Glow"], "tags": ["glow"]}
            ]), encoding="utf-8")
            self.assertEqual(retrieve_visual_references(style_mix={"Modern Glow": 100}, instructions="glow"), [])


if __name__ == "__main__":
    unittest.main()
