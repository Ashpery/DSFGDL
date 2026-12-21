import unittest

from dsfgdl_ai import AIError, validate_decoration_plan
from style_profiles import normalize_style_mix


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
