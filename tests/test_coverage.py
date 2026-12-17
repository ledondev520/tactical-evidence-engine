"""Location coverage counts casts. A repeat cast cannot inflate round hits."""
import json
from pathlib import Path
import unittest

from engine.analysis import summarize


class CoverageTests(unittest.TestCase):
    def test_distinct_rounds_and_missing_origins(self):
        rows = [dict(team="1", map="lotus", side="defender", buy="full", n=1, op=0,
                     observed=1, heat={"smoke": [[65, 1, 2, {}]]}, missing={"smoke": 1})]
        report = summarize(rows, "1", "lotus", group="smoke")
        self.assertEqual((report["mapped"], report["missing"]), (2, 1))
        self.assertEqual((report["cells"][65], report["n"]), (1, 1))
        empty = summarize(rows, "1", "lotus", group="setup")
        self.assertEqual((empty["mapped"], empty["missing"]), (0, 0))

    def test_abyss_smoke_and_all_families(self):
        path = Path(__file__).resolve().parents[1] / "web/data/shards/281-abyss.json"
        rows = json.loads(path.read_bytes())
        for group, mapped in [("smoke", 150), ("all", 925)]:
            report = summarize(rows, "281", "abyss", group=group)
            self.assertEqual((report["mapped"], report["missing"], report["n"]), (mapped, 1, 43))
