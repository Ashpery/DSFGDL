import unittest

from dsfgdl_ai import AIError, validate_decoration_plan


class DecorationValidationTests(unittest.TestCase):
    def test_valid_plan_is_normalized(self):
        result = validate_decoration_plan({
            "objects": [{"type": "glow", "x": 12, "y": 24, "color": "#aabbcc"}]
        })
        self.assertEqual(result["objects"][0]["color"], "#AABBCC")
        self.assertEqual(result["objects"][0]["opacity"], 1.0)

    def test_rejects_gameplay_type(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "portal", "x": 0, "y": 0}]})

    def test_rejects_out_of_range_coordinates(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": [{"type": "block", "x": 100001, "y": 0}]})

    def test_rejects_non_array_objects(self):
        with self.assertRaises(AIError):
            validate_decoration_plan({"objects": {}})


if __name__ == "__main__":
    unittest.main()
