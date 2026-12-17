"""No downloaded records or network needed. Feed objects below are synthetic."""
from collections import Counter
from io import StringIO
import json
from pathlib import Path
import tempfile
import shutil
import subprocess
import unittest
from unittest.mock import patch

from engine.grid import economy, family, locate, merge, snapshot, stream_series, voxel
from engine.analysis import Cube, anti_strat, compare, summarize, wilson
from scripts.aggregate_grid_cloud import OUTPUT, ROOT, build, games_index, plan, write_result

BOUNDS = {"min": {"x": 0, "y": 0}, "max": {"x": 100, "y": 100}}


def team(tid, hold=False):
    players = []
    for i in range(5):
        items = [{"id": "operator", "quantity": 1}] if hold and not i else []
        players.append(dict(id=tid+str(i), character={"name": "agent"}, position=dict(x=0, y=0),
                            inventory=dict(items=items)))
    return dict(id=tid, name=tid, loadoutValue=22000, side="defender", players=players)


def game(gid="g"):
    return dict(id=gid, map=dict(name="map", bounds=BOUNDS), teams=[team("a", True), team("b")])


def event(kind, actor="", target="", full=None):
    e = dict(id=kind, type=kind, actor=dict(id=actor), target=dict(id=target),
             includesFullState=bool(full))
    if full:
        e["seriesState"] = {"games": [full]}
    return e


def ability():
    e = event("player-used-ability", "a0", "trapwire")
    e["actor"]["state"] = dict(teamId="a", game=dict(position=dict(x=99, y=1)))
    return e


def extra():
    return dict(in_grid=True, series_id="s", grid_event_id="player-used-ability",
                player_id="a0", game_id="g", quality="ok",
                interpolated=dict(position=dict(x=5, y=95, z=-1)))


def feed(gid="g"):
    return [event("grid-started-feed"), event("game-started-round", gid, "r", game(gid)),
            ability(), event("round-ended-freezetime", "r", "f", game(gid)),
            event("game-ended-round", gid, "r", game(gid))]


def collect(events, valid=None, audit=None):
    seq = 0
    envelopes = []
    for e in events:
        seq = 1 if e["type"] == "grid-started-feed" else seq+1
        envelopes.append(dict(seriesId="s", sequenceNumber=seq, events=[e]))
    return list(stream_series(envelopes, [extra()], "s", {(1, "g")} if valid is None else valid,
                              Counter() if audit is None else audit))


class SpatialTests(unittest.TestCase):
    def test_edges_negative_height(self):
        self.assertEqual(voxel(dict(x=100, y=100, z=-1), BOUNDS), (9, -1))
        self.assertEqual(voxel(dict(x=0, y=0, z=400), BOUNDS), (90, 2))

    def test_invalid_bounds_and_points(self):
        for obj in [None, {}, dict(x=101, y=0), dict(x=0, y=float("nan"))]:
            self.assertIsNone(voxel(obj, BOUNDS))
        self.assertIsNone(voxel(dict(x=1, y=2), {}))

    def test_join(self):
        self.assertEqual(locate(ability(), extra(), "g", BOUNDS), ((0, -1), "interpolated"))

    def test_foreign_or_unlinked(self):
        for change in [dict(in_grid=False), dict(game_id="other"), dict(player_id="other"),
                       dict(grid_event_id=None)]:
            self.assertEqual(locate(ability(), extra() | change, "g", BOUNDS), ((99, None), "feed"))

    def test_bad_gap(self):
        s = extra() | dict(quality="gap_exceeded", frame_before=dict(offset_ms=-70, position=dict(x=12,y=98,z=200)),
                           frame_after=dict(offset_ms=800, position=dict(x=0,y=0)))
        self.assertEqual(locate(ability(), s, "g", BOUNDS), ((1, 1), "nearby"))
        s["frame_before"]["offset_ms"] = -501
        self.assertEqual(locate(ability(), s, "g", BOUNDS), ((99, None), "feed"))

    def test_missing(self):
        e = ability()
        del e["actor"]["state"]
        self.assertEqual(locate(e, None, "g", BOUNDS), (None, "missing"))

    def test_families(self):
        self.assertEqual([family(x) for x in ["trapwire", "dark-cover", "recon-bolt", None]],
                         ["setup", "smoke", "recon", "other"])


class FeedTests(unittest.TestCase):
    def test_partial_merge(self):
        g = merge(game(), dict(teams=[dict(id="a", players=[dict(id="a1", money=500)])]))
        self.assertEqual(len(g["teams"]), 2)
        self.assertEqual(len(g["teams"][0]["players"]), 5)
        self.assertEqual(g["teams"][0]["players"][1]["money"], 500)
        self.assertTrue(snapshot(g)["a"]["holders"])

    def test_freeze_cast_and_inventory(self):
        a,b = collect(feed())
        self.assertEqual(a["holders"], [("agent", (90, None))])
        self.assertEqual(b["holders"], [])
        self.assertEqual(a["casts"], [("setup", (0, -1), "interpolated")])

    def test_unknown_inventory(self):
        g = game()
        del g["teams"][1]["players"][0]["inventory"]
        self.assertIsNone(snapshot(g)["b"]["holders"])

    def test_invalid_and_second_session(self):
        self.assertEqual(collect(feed(), set()), [])
        self.assertEqual(len(collect(feed()+feed(), {(2,"g")})), 2)

    def test_game_rollback(self):
        self.assertEqual(collect(feed()+[event("series-!started-game", "s","g")]), [])

    def test_round_rollback(self):
        self.assertEqual(collect(feed()+[event("game-!started-round", "g","r")]), [])

    def test_uncertain_rollback(self):
        events = feed()
        events.insert(3, event("player-!used-ability"))
        self.assertEqual(collect(events), [])

    def test_bad_sequence(self):
        with self.assertRaises(ValueError):
            collect(feed()[1:])

    def test_duplicate_cast(self):
        events = feed()
        events.insert(3, ability())
        self.assertEqual(len(collect(events)[0]["casts"]),1)

    def test_incomplete(self):
        self.assertEqual(collect(feed()[:-1]), [])
        events = feed()
        events[3]["includesFullState"] = False
        self.assertEqual(collect(events), [])

    def test_economy(self):
        self.assertEqual([economy(v) for v in [None,-1,0,9999,10000,19999,20000]],
                         ["unknown","unknown","eco","eco","light","light","full"])


class AggregateTests(unittest.TestCase):
    def test_wilson(self):
        self.assertIsNone(wilson(0,0))
        self.assertAlmostEqual(wilson(5,10)[0],.23659309,places=6)
        self.assertAlmostEqual(wilson(0,10)[1],.2775328,places=6)
        with self.assertRaises(ValueError):
            wilson(2,1)

    def test_round_not_cast_count(self):
        cube = Cube()
        a,b = collect(feed())
        a["casts"] *= 4
        cube.add(a)
        cube.add(b)
        self.assertEqual(cube.export()[0]["heat"]["setup"], [[0,1,4,{-1:4}]])
        p = summarize(cube.export(),"a","map")
        self.assertEqual((p["n"],p["op"],p["observed"]), (1,1,1))
        self.assertTrue(anti_strat(p)["small"])
        self.assertEqual(compare(p,summarize(cube.export(),"b","map"))["own"],0)
        self.assertIsNone(anti_strat(summarize(cube.export(),"a","map",group="smoke")))

    def test_filter_and_absent_observations(self):
        cube = Cube()
        a,_ = collect(feed())
        cube.add(a | {"side":"attacker", "buy":"eco", "holders":None})
        cube.add(a)
        p = summarize(cube.export(), "a", "map", "attacker", "eco")
        self.assertEqual((p["n"],p["observed"],p["op_ci"]),(1,0,None))
        self.assertIsNone(compare(p,summarize(cube.export(),"a","unknown")))

    def test_bundled_totals(self):
        data = json.loads(OUTPUT.read_text())
        self.assertEqual(sum(r["n"] for r in data["rows"]), 2*data["audit"]["rounds"])
        for row in data["rows"]:
            self.assertLessEqual(row["op"],row["observed"])
            self.assertLessEqual(row["observed"],row["n"])
            self.assertEqual(sum(row["sources"].values()),
                             sum(v[2] for v in row["heat"].get("all",[]))+row["missing"].get("all",0))
            for values in row["heat"].values():
                for cell,hits,events,heights in values:
                    self.assertTrue(0<=cell<100 and 0<hits<=row["n"] and hits<=events)
                    self.assertLessEqual(sum(heights.values()),events)
        if data["mode"]=="sample":
            self.assertEqual(data["audit"]["games"],4)
            self.assertEqual(data["audit"]["rounds"],83)
            p = summarize(data["rows"],"281","haven")
            self.assertEqual((p["n"],p["op"],p["cells"][51]),(23,3,12))


class JobTests(unittest.TestCase):
    def test_valid_games_only(self):
        stream = StringIO("title,series_id,game_id,finished,session,session_valid\n"
                          "val,s,g,True,2,True\nval,s,r,True,1,False\n"
                          "val,s,b,False,2,True\nlol,s,h,True,2,True\n")
        self.assertEqual(games_index(stream,{"s"}),{"s":{(2,"g")}})

    def test_reject_internal_path(self):
        with self.assertRaises(ValueError):
            plan(ROOT,False)

    @patch("scripts.aggregate_grid_cloud.cloud_host", return_value=False)
    def test_cloud_flag_not_enough(self, _):
        with tempfile.TemporaryDirectory() as t, self.assertRaisesRegex(ValueError,"GCP"):
            plan(Path(t),True)

    def test_local_refuses_before_opening_feeds(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            (root/"val").mkdir()
            (root/"val/series.csv").write_text("series_id\n1\n2\n3\n4\n")
            with self.assertRaisesRegex(ValueError,"full index"):
                plan(root,False)

    @unittest.skipUnless(shutil.which("zstd"),
                         "Install the zstd CLI for compressed fixtures")
    def test_gcp_input_contract(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for folder in ["meta", "val", "val-ability-supplements"]:
                (root/folder).mkdir()
            files = ["val/events_10_grid.jsonl.zst","val-ability-supplements/10.jsonl.zst"]
            (root/"val/series.csv").write_text("series_id,file,ability_supplement\n10,"+
                                              ",".join(files)+"\n")
            (root/"meta/games.csv").write_text("title,series_id,game_id,finished,session,session_valid\n"
                                              "val,10,g,True,1,True\n")
            fixture = [dict(seriesId="10",sequenceNumber=i,events=[e])
                       for i,e in enumerate(feed(),1)]
            for path, records in zip(files, [fixture, [extra() | dict(series_id="10")]]):
                body = "".join(json.dumps(x)+"\n" for x in records)
                subprocess.run(["zstd","-q","-o",str(root/path)],input=body.encode(),check=True)
            with patch("scripts.aggregate_grid_cloud.cloud_host", return_value=True):
                selected = plan(root,True)
            result = build(root,selected,"cloud")
            self.assertEqual(result["audit"]["rounds"],1)
            self.assertEqual(result["audit"]["interpolated"],1)
            self.assertEqual(len(result["rows"]),2)
            self.assertEqual(plan(root,False),selected)

    def test_bad_export_preserves_previous(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/"result.json"
            write_result({"n": 1},dest)
            with self.assertRaises(ValueError):
                write_result({"n":float("nan")},dest)
            self.assertEqual(json.loads(dest.read_text()),{"n":1})


if __name__ == "__main__":
    unittest.main()
