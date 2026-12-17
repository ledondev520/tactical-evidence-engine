#!/usr/bin/env python3
"""Split the checked-in v1 aggregate offline. Never read a GRID stream."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.analysis import label, summarize, wilson
from scripts.aggregate_grid_cloud import OUTPUT, write_result

RIVALS = ("1079", "97", "96", "281", "337")
LAYERS = ("all", "smoke", "setup", "recon", "operator")
MIN_ROUNDS = 50


def fisher(k, n, j, m):
    """Two-sided fixed-margin exact test, including probability ties."""
    total = k + j

    def weight(i):
        return comb(n, i) * comb(m, total - i)

    observed = weight(k)
    support = range(max(0, total - m), min(total, n) + 1)
    return sum(w for i in support if (w := weight(i)) <= observed) / comb(n + m, total)


def counts(rows, layer):
    if layer == "operator":
        starts, observed = Counter(), 0
        for row in rows:
            if row["buy"] == "full":
                observed += row["observed"]
                starts.update({int(i): v for i, v in row["starts"].items()})
        return observed, starts
    p = summarize(rows, rows[0]["team"], rows[0]["map"], group=layer)
    return p["n"], p["cells"]


def screen(pairs, home, size):
    tests = 0
    candidates = []
    for (team, game_map), rows in sorted(pairs.items()):
        if team not in RIVALS or (home, game_map) not in pairs:
            continue
        for layer in LAYERS:
            n, theirs = counts(rows, layer)
            m, ours = counts(pairs[home, game_map], layer)
            if min(n, m) < MIN_ROUNDS:
                continue
            # Count all squares, including empty ones and those below the display floor.
            tests += size ** 2
            for cell in sorted(theirs.keys() | ours.keys()):
                k, j = theirs[cell], ours[cell]
                if max(k, j) < 20:
                    continue
                candidates.append((fisher(k, n, j, m), team, game_map, layer, cell, k, n, j, m))

    featured = []
    taken, maps = set(), set()
    for p, team, game_map, layer, cell, k, n, j, m in sorted(candidates):
        if p * tests >= .05:
            break
        if team in taken or game_map in maps:
            continue
        taken.add(team)
        maps.add(game_map)
        featured.append(dict(team=team, map=game_map, layer=layer, cell=cell, label=label(cell),
                             rival=[k, n], home=[j, m], rival_ci=wilson(k, n), home_ci=wilson(j, m),
                             delta_pp=100 * (k / n - j / m), p=p, adjusted_p=p * tests))
    return tests, featured


def split(source=OUTPUT):
    raw = source.read_bytes()
    data = json.loads(raw)
    digest = sha256(raw).hexdigest()
    if data["version"] != 1 or data["size"] != 10 or not data["rows"]:
        raise ValueError("Expected a nonempty version 1 aggregate")
    if source == OUTPUT and data["mode"] == "cloud" and data["audit"]["indexed"] == 857:
        receipt = json.loads((ROOT / "evidence/cloud_857_receipt.json").read_text())
        if digest != receipt["artifact"]["sha256"]:
            raise ValueError("Cloud receipt mismatch. Reconcile the input before rebuilding.")
    rows = data.pop("rows")
    pairs = defaultdict(list)
    index = defaultdict(Counter)
    for row in rows:
        team, game_map = row["team"], row["map"]
        if (team not in data["teams"] or not re.fullmatch(r"[0-9]+", team)
                or not re.fullmatch(r"[a-z0-9_-]+", game_map)):
            raise ValueError("Invalid team or map")
        pairs[team, game_map].append(row)
        index[team][game_map] += row["n"]
    if sum(r["n"] for r in rows) != data["audit"]["rounds"] * 2:
        raise ValueError("Incomplete team rounds")

    tests, briefs = screen(pairs, data["home"], data["size"])
    summary = {}
    for team in (data["home"], *RIVALS):
        if team not in index:
            continue
        group = [r for r in rows if r["team"] == team]
        summary[team] = dict(rounds=sum(index[team].values()), casts=sum(sum(r["sources"].values()) for r in group),
                             holds=sum(r["op"] for r in group), observed=sum(r["observed"] for r in group))
    data.update(index=index, summary=summary, sha256=digest, tests=tests, briefs=briefs,
                unknown=[f for f in ("side", "buy") if any(r[f] == "unknown" for r in rows)])
    if len(json.dumps(data).encode()) >= 150_000:
        raise ValueError("Manifest exceeds the first-load budget")
    for (team, game_map), group in pairs.items():
        write_result(group, source.parent / "shards" / f"{team}-{game_map}.json")
    write_result(data, source.parent / "manifest.json")
    return data


if __name__ == "__main__":
    manifest = split()
    print(sum(map(len, manifest["index"].values())), "shards,", manifest["tests"], "comparisons")
    for brief in manifest["briefs"]:
        print(manifest["teams"][brief["team"]], brief)
