import unittest
from geo import analyze, report


class TestAnalyze(unittest.TestCase):
    def test_detect_alias_case_insensitive(self):
        d = analyze.detect("Empfehlenswert sind Iliada und JORDAN OLIVENÖL.", ["Jordan Olivenöl"])
        self.assertTrue(d["mentioned"])
        self.assertGreater(d["first_position_pct"], 50)

    def test_detect_not_mentioned(self):
        self.assertFalse(analyze.detect("Iliada ist gut.", ["Jordan Olivenöl"])["mentioned"])

    def test_parse_json_with_noise(self):
        self.assertEqual(analyze.parse_json('Hier: {"a": 1} fertig')["a"], 1)
        self.assertIsNone(analyze.parse_json("kein json"))

    def test_summarize_and_render(self):
        res = [
            {"provider": "x", "prompt": "q", "detect": {"mentioned": True},
             "analysis": {"brands_mentioned": ["Jordan Olivenöl", "Iliada"], "our_brand_rank": 1,
                          "sources_or_reasons": ["Auszeichnungen"]}},
            {"provider": "x", "prompt": "q", "detect": {"mentioned": False},
             "analysis": {"brands_mentioned": ["Iliada"], "our_brand_rank": None, "sources_or_reasons": []}},
        ]
        s = analyze.summarize("Jordan Olivenöl", res)
        self.assertEqual(s["mention_rate_pct"], 50)
        self.assertEqual(s["top_competitors"][0], ("Iliada", 2))
        self.assertIn("GEO-Audit", report.render(s, res, "1. Test"))


if __name__ == "__main__":
    unittest.main()
