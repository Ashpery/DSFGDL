import base64
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from gd_level import (
    LevelFormatError,
    analyze_level,
    apply_decoration_to_level,
    detect_level_format,
    export_level,
    import_level,
    parse_gd_object,
    serialize_decoration_plan,
)
from server import Handler
from session_store import SessionError, list_sessions, load_session, save_session

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_GDLVL = REPO_ROOT / "Impossible 2.gdlvl"


def _make_sample_gmd_bytes(name: str = "Test Layout") -> bytes:
    k4 = (
        "kS38,1_40_2_125_3_255_11_255_12_255_13_255_4_-1_6_1000_7_1_15_1_18_0_8_1;"
        "1,1,2,105,3,15,21,1,57,1;"
        "1,8,2,225,3,15,21,2,57,2;"
        "1,13,2,960,3,75;"
        "1,1,2,1200,3,45;"
    )
    xml = (
        '<?xml version="1.0"?>'
        '<plist version="1.0" gjver="2.0"><dict>'
        "<k>kCEK</k><i>4</i>"
        f"<k>k2</k><s>{name}</s>"
        f"<k>k4</k><s>{k4}</s>"
        "<k>k21</k><i>2</i>"
        "</dict></plist>"
    )
    return xml.encode("utf-8")


class GDLevelFormatTests(unittest.TestCase):
    def test_detects_and_imports_gmd_xml(self):
        raw = _make_sample_gmd_bytes("Neon Test")
        self.assertEqual(detect_level_format(raw, filename="level.gmd"), "gmd")
        level = import_level(raw, filename="level.gmd")
        self.assertEqual(level.source_format, "gmd")
        self.assertEqual(level.name, "Neon Test")
        self.assertEqual(len(level.raw_objects), 4)

    def test_analyzes_gmd_and_splits_sections(self):
        level = import_level(_make_sample_gmd_bytes())
        analysis = analyze_level(level, section_width=900.0)
        self.assertEqual(analysis["object_count"], 4)
        self.assertEqual(analysis["used_groups"], [1, 2])
        self.assertIn(1, analysis["used_color_channels"])
        self.assertIn(1000, analysis["used_color_channels"])
        self.assertGreaterEqual(len(analysis["sections"]), 2)
        self.assertIn("Ship", analysis["sections"][1]["gamemodes"])
        self.assertGreaterEqual(len(analysis["sections"][0]["gameplay_anchors"]), 2)

    def test_rejects_malformed_and_empty_levels(self):
        with self.assertRaises(LevelFormatError):
            import_level(b"")
        with self.assertRaises(LevelFormatError):
            import_level(b"<plist><dict><k>k2</k><s>No k4</s></dict></plist>")
        with self.assertRaises(LevelFormatError):
            import_level(b"not-valid-base64!!!")

    def test_serializes_ai_plan_with_non_touch_ldm_and_safe_ids(self):
        plan = {
            "objects": [
                {
                    "type": "glow",
                    "x": 150,
                    "y": 90,
                    "color": "#00ffaa",
                    "scale": 2.0,
                    "rotation": 45,
                    "opacity": 0.75,
                    "layer": "glow",
                    "group": "frame",
                    "ldm": True,
                },
                {
                    "type": "text",
                    "x": 200,
                    "y": 140,
                    "color": "#ffffff",
                    "text": "DSFGDL",
                },
            ],
            "notes": "Test plan",
        }
        serialized = serialize_decoration_plan(plan, used_groups={1, 2}, used_colors={1, 2, 1000})
        self.assertEqual(serialized["master_group"], 3)
        self.assertEqual(serialized["named_groups"]["frame"], 4)
        self.assertEqual(serialized["allocated_color_channels"], [3, 4])
        self.assertEqual(len(serialized["gd_objects"]), 2)

        first = parse_gd_object(serialized["gd_objects"][0])
        self.assertEqual(first["121"], "1")
        self.assertEqual(first["103"], "1")
        self.assertEqual(first["57"], "3.4")
        self.assertEqual(first["24"], "7")

        second = parse_gd_object(serialized["gd_objects"][1])
        self.assertEqual(second["1"], "914")
        self.assertEqual(base64.b64decode(second["31"]).decode("utf-8"), "DSFGDL")

    def test_exports_separate_copy_preserving_original_gameplay(self):
        original_bytes = _make_sample_gmd_bytes("Source Level")
        original = import_level(original_bytes)
        original_snapshot = list(original.raw_objects)

        plan = {
            "objects": [
                {"type": "block", "x": 300, "y": 120, "color": "#2288FF"},
                {"type": "glow", "x": 300, "y": 120, "color": "#2288FF", "ldm": True},
            ],
            "notes": "Section 1 framing",
        }
        decorated, stats = apply_decoration_to_level(original, [plan])
        self.assertEqual(original.raw_objects, original_snapshot)
        self.assertEqual(original.name, "Source Level")
        self.assertEqual(decorated.name, "Source Level (DSFGDL)")
        self.assertEqual(stats["original_object_count"], 4)
        self.assertEqual(stats["added_object_count"], 2)
        self.assertEqual(decorated.raw_objects[:4], original_snapshot)

        # Round-trip export to both .gmd and .gdlvl
        gmd_out = export_level(decorated, output_format="gmd")
        reimported_gmd = import_level(gmd_out, filename="out.gmd")
        self.assertEqual(reimported_gmd.source_format, "gmd")
        self.assertEqual(len(reimported_gmd.raw_objects), 6)
        self.assertEqual(reimported_gmd.raw_objects[:4], original_snapshot)

        gdlvl_out = export_level(decorated, output_format="gdlvl")
        reimported_gdlvl = import_level(gdlvl_out, filename="out.gdlvl")
        self.assertEqual(reimported_gdlvl.source_format, "gdlvl")
        self.assertEqual(len(reimported_gdlvl.raw_objects), 6)
        self.assertEqual(reimported_gdlvl.raw_objects[:4], original_snapshot)

    @unittest.skipUnless(SAMPLE_GDLVL.is_file(), "Impossible 2.gdlvl sample not present")
    def test_real_impossible_2_gdlvl_round_trip(self):
        raw = SAMPLE_GDLVL.read_bytes()
        self.assertEqual(detect_level_format(raw, filename=SAMPLE_GDLVL.name), "gdlvl")
        level = import_level(raw, filename=SAMPLE_GDLVL.name)
        self.assertEqual(level.name, "Impossible 2")
        self.assertGreater(len(level.raw_objects), 30000)

        analysis = analyze_level(level, section_width=1500.0)
        self.assertGreater(len(analysis["sections"]), 10)

        plan = {
            "objects": [
                {"type": "glow", "x": 150, "y": 150, "color": "#44AAFF", "ldm": True}
            ]
        }
        decorated, stats = apply_decoration_to_level(level, [plan])
        self.assertEqual(stats["original_object_count"], len(level.raw_objects))
        self.assertEqual(stats["added_object_count"], 1)
        # Ensure allocated group and channel do not collide with any existing ones in Impossible 2
        for gid in stats["allocated_groups"]:
            self.assertNotIn(gid, analysis["used_groups"])
        for cid in stats["allocated_color_channels"]:
            self.assertNotIn(cid, analysis["used_color_channels"])

        exported = export_level(decorated, output_format="gdlvl")
        reimported = import_level(exported, filename="Impossible 2 (DSFGDL).gdlvl")
        self.assertEqual(reimported.name, "Impossible 2 (DSFGDL)")
        self.assertEqual(len(reimported.raw_objects), len(level.raw_objects) + 1)
        self.assertEqual(reimported.raw_objects[:-1], level.raw_objects)


class SessionStoreTests(unittest.TestCase):
    def test_save_load_and_list_sessions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            saved = save_session(
                {
                    "session_id": "level_demo_01",
                    "level_name": "Demo",
                    "source_format": "gmd",
                    "style_mix": {"Modern Glow": 70, "Detailed Tech": 30},
                    "sections": {"section-01": {"approved": True}},
                },
                base_dir=tmpdir,
            )
            self.assertEqual(saved["level_name"], "Demo")
            loaded = load_session("level_demo_01", base_dir=tmpdir)
            self.assertEqual(loaded["sections"]["section-01"]["approved"], True)
            listed = list_sessions(base_dir=tmpdir)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["session_id"], "level_demo_01")

    def test_rejects_path_traversal_session_id(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(SessionError):
                save_session({"session_id": "../evil"}, base_dir=tmpdir)
            with self.assertRaises(SessionError):
                load_session("../evil", base_dir=tmpdir)


class BackendHTTPServerTests(unittest.TestCase):
    def test_level_and_session_endpoints_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            prev_dir = os.environ.get("DSFGDL_SESSIONS_DIR")
            os.environ["DSFGDL_SESSIONS_DIR"] = tmpdir
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{port}"
                with urllib.request.urlopen(base + "/health", timeout=5) as resp:
                    health = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(health["ok"])

                # Analyze .gmd level via HTTP
                gmd_b64 = base64.b64encode(_make_sample_gmd_bytes("HTTP Level")).decode("ascii")
                req = urllib.request.Request(
                    base + "/api/level/analyze",
                    data=json.dumps({"level_base64": gmd_b64, "filename": "http.gmd"}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:5173"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "http://127.0.0.1:5173")
                    analyzed = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(analyzed["ok"])
                self.assertEqual(analyzed["result"]["name"], "HTTP Level")

                # Export decorated .gdlvl via HTTP
                export_req = urllib.request.Request(
                    base + "/api/level/export",
                    data=json.dumps({
                        "level_base64": gmd_b64,
                        "filename": "http.gmd",
                        "output_format": "gdlvl",
                        "plans": [{"objects": [{"type": "glow", "x": 120, "y": 60, "color": "#FF4488"}]}],
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(export_req, timeout=5) as resp:
                    exported = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(exported["ok"])
                self.assertEqual(exported["result"]["format"], "gdlvl")
                self.assertEqual(exported["result"]["stats"]["total_object_count"], 5)

                # Save and load session
                save_req = urllib.request.Request(
                    base + "/api/sessions/save",
                    data=json.dumps({"session_id": "http_sess", "level_name": "HTTP Level"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(save_req, timeout=5) as resp:
                    self.assertTrue(json.loads(resp.read().decode("utf-8"))["ok"])

                load_req = urllib.request.Request(
                    base + "/api/sessions/load",
                    data=json.dumps({"session_id": "http_sess"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(load_req, timeout=5) as resp:
                    loaded = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(loaded["result"]["level_name"], "HTTP Level")
            finally:
                server.shutdown()
                server.server_close()
                if prev_dir is None:
                    os.environ.pop("DSFGDL_SESSIONS_DIR", None)
                else:
                    os.environ["DSFGDL_SESSIONS_DIR"] = prev_dir


if __name__ == "__main__":
    unittest.main()
