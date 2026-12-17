"""Offline regressions for the cloud report and the independent statistical screen."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from engine.analysis import label, wilson
from scripts.aggregate_grid_cloud import OUTPUT, ROOT
from scripts.shard_scouting_data import counts, fisher, screen, split


class StatisticalTests(unittest.TestCase):
    def test_fisher_two_sided_with_ties_and_zeros(self):
        self.assertAlmostEqual(fisher(1, 10, 11, 14), 0.0027594561852200836)
        self.assertEqual(fisher(0, 3, 3, 3), .1)
        self.assertEqual(fisher(0, 100, 0, 200), 1)
        self.assertEqual(fisher(121, 265, 2, 289), fisher(2, 289, 121, 265))

    def test_operator_uses_full_complete_only(self):
        rows = [dict(buy="full", n=70, observed=60, starts={"1": 17}),
                dict(buy="light", n=40, observed=40, starts={"1": 4})]
        self.assertEqual(counts(rows, "operator"), (60, Counter({1: 17})))

    def test_screen_rejects_small_and_unadjusted_only(self):
        def example(n, hits):
            return {(team, "map"): [dict(team=team, map="map", side="defender", buy="eco",
                                         heat={"all": [[0, k, k, {}]]}, n=n, op=0, observed=n)]
                    for team, k in (("79", 10), ("96", hits))}
        self.assertEqual(screen(example(49, 49), "79", 10), (0, []))
        self.assertLess(fisher(22, 50, 10, 50), .05)
        self.assertEqual(screen(example(50, 22), "79", 10), (400, []))

    def test_bad_path_and_incomplete_input_leave_manifest_alone(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "test.json"
            manifest = path.with_name("manifest.json")
            manifest.write_text("previous")
            for name in ("../outside", "haven"):
                doc = dict(version=1, size=10, mode="sample", audit={"rounds": 1},
                           teams={"1": "A"}, rows=[dict(team="1", map=name, n=1)])
                path.write_text(json.dumps(doc))
                with self.assertRaises(ValueError):
                    split(path)
                self.assertEqual(manifest.read_text(), "previous")


class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(OUTPUT.read_bytes())
        cls.index_file = OUTPUT.with_name("manifest.json")
        cls.manifest = json.loads(cls.index_file.read_bytes())
        cls.receipt = json.loads((ROOT / "evidence/cloud_857_receipt.json").read_bytes())
        cls.pairs = defaultdict(list)
        for row in cls.source["rows"]:
            cls.pairs[row["team"], row["map"]].append(row)

    def shard(self, team, game_map):
        return OUTPUT.parent / "shards" / f"{team}-{game_map}.json"

    def test_receipt_link_and_preserved_metadata(self):
        digest = sha256(OUTPUT.read_bytes()).hexdigest()
        self.assertEqual(digest, self.manifest["sha256"])
        for key in self.source.keys() - {"rows"}:
            self.assertEqual(self.manifest[key], self.source[key])
        if self.source["audit"]["indexed"] == 857:
            self.assertEqual(digest, self.receipt["artifact"]["sha256"])
            totals = self.receipt["coverage_and_totals"]
            self.assertEqual(len(self.pairs), 1094)
            self.assertEqual(sum(sum(r["sources"].values()) for r in self.source["rows"]),
                             totals["total_ability_cast_events"])
            self.assertEqual(self.manifest["summary"]["79"]["rounds"], totals["home_team_rounds"])

    def test_all_shards_lossless_including_z_counts_and_missing(self):
        index = self.manifest["index"]
        self.assertEqual({(t, m) for t in index for m in index[t]}, set(self.pairs))
        for (team, game_map), rows in self.pairs.items():
            data = json.loads(self.shard(team, game_map).read_bytes())
            self.assertEqual(data, rows)
            self.assertEqual(sum(r["n"] for r in data), index[team][game_map])

    def test_first_view_and_every_preset_budget(self):
        size = self.index_file.stat().st_size
        self.assertLess(size, 150_000)
        for b in self.manifest["briefs"] or [self.manifest["initial"]]:
            cost = size + sum(self.shard(t, b["map"]).stat().st_size
                              for t in (b["team"], self.source["home"]) if (t, b["map"]) in self.pairs)
            self.assertLess(cost, 300_000)
            if self.source["audit"]["indexed"] == 857:
                self.assertLess(cost * 10, OUTPUT.stat().st_size)

    def test_reproducible_selection(self):
        tests, briefs = screen(self.pairs, self.source["home"], self.source["size"])
        self.assertEqual(tests, self.manifest["tests"])
        self.assertEqual(json.loads(json.dumps(briefs)), self.manifest["briefs"])
        if self.source["audit"]["indexed"] == 857:
            self.assertEqual(tests, 14600)
            self.assertEqual([b["label"] for b in briefs], ["F7", "C6", "G3", "G4", "C8"])
            self.assertEqual(len({b["team"] for b in briefs}), 5)
            self.assertEqual(len({b["map"] for b in briefs}), 5)

    def test_briefs_recount_distinct_rounds_and_intervals(self):
        for b in self.manifest["briefs"]:
            self.assertEqual(b["label"], label(b["cell"]))
            for key, team in (("rival", b["team"]), ("home", self.source["home"])):
                rows = self.pairs[team, b["map"]]
                n = sum(r["n"] for r in rows)
                hits = sum(k for r in rows for c, k, _, _ in r["heat"].get(b["layer"], []) if c == b["cell"])
                self.assertEqual([hits, n], b[key])
                self.assertGreaterEqual(n, 50)
                self.assertEqual(list(wilson(hits, n)), b[key+"_ci"])
            k, n = b["rival"]
            j, m = b["home"]
            self.assertAlmostEqual(b["delta_pp"], 100 * (k/n - j/m))
            self.assertEqual(b["adjusted_p"], fisher(k, n, j, m) * self.manifest["tests"])
            self.assertLess(b["adjusted_p"], .05)

    def test_lightweight_split_writes_usable_files(self):
        with TemporaryDirectory() as d:
            sample = dict(version=1, size=10, mode="sample", audit={"rounds": 2}, teams={"1":"A", "2":"B"},
                          home=None, rows=[dict(team=t, map="test", n=2, buy="unknown", side="attacker")
                                           for t in ("1", "2")])
            source = Path(d) / "test.json"
            source.write_text(json.dumps(sample))
            index = split(source)
            self.assertEqual(index["briefs"], [])
            self.assertEqual(index["unknown"], ["buy"])
            self.assertEqual(json.loads(source.read_text()), sample)
            self.assertEqual(json.loads((Path(d)/"shards/1-test.json").read_text()), sample["rows"][:1])
