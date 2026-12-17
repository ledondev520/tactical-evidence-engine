#!/usr/bin/env python3
"""Indexed, read-only GRID input. No expansion to files and no raw output."""
import argparse
from collections import Counter, defaultdict
import csv
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.grid import SIZE, stream_series
from engine.analysis import SMALL, Cube, anti_strat, summarize

REVISION = "af2355877299e99b27e247951415e6fb5a40fc82"
SAMPLE = ("2819686", "2819690")
API = "https://api.github.com/repos/cloud9esports/stl-hackathon-2026-grid-starter/contents/"
OUTPUT = ROOT / "web/data/aggregated_scouting.json"
LIMIT = 5 * 1024 ** 2


def cloud_host():
    if platform.system() != "Linux":
        return False
    product = Path("/sys/class/dmi/id/product_name")
    return bool(os.environ.get("CLOUD_RUN_JOB") or
                (product.exists() and product.read_text().strip() == "Google Compute Engine"))


def safe_path(root, name):
    root = root.resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path.is_relative_to(ROOT):
        raise ValueError("Input must stay inside an external data directory")
    return path


def plan(root, cloud):
    root = root.resolve()
    if root.is_relative_to(ROOT) or ROOT.is_relative_to(root):
        raise ValueError("Use an external sibling directory")
    if cloud and not cloud_host():
        raise ValueError("Full runs require a GCP worker")
    idx = safe_path(root, "val/series.csv")
    if not cloud and idx.stat().st_size >= LIMIT:
        raise ValueError("Local index exceeds size limit")
    with idx.open(encoding="utf-8-sig", newline="") as f:
        selected = []
        for row in csv.DictReader(f):
            selected.append(row)
            if not cloud and len(selected) > 3:
                raise ValueError("Refusing a full index locally. Use --sample or a GCP worker")
    if not selected or len({r["series_id"] for r in selected}) != len(selected):
        raise ValueError("Empty or duplicated series index")
    inputs = [idx, safe_path(root, "meta/games.csv")]
    for r in selected:
        sid = r["series_id"]
        if not sid.isdigit() or r["file"] != f"val/events_{sid}_grid.jsonl.zst":
            raise ValueError("Unexpected series path")
        inputs.append(safe_path(root, r["file"]))
        if r["ability_supplement"]:
            if r["ability_supplement"] != f"val-ability-supplements/{sid}.jsonl.zst":
                raise ValueError("Unexpected supplement path")
            inputs.append(safe_path(root, r["ability_supplement"]))
    if not cloud and sum(p.stat().st_size for p in inputs) >= LIMIT:
        raise ValueError("Local inputs must total less than 5 MiB")
    return selected


@contextmanager
def source(root, name):
    if root is not None:
        with safe_path(root, name).open("rb") as f:
            yield f
        return
    # Two fixed sample series only. The public API response streams into the decoder.
    with subprocess.Popen(["curl", "-fsSL", "--max-time", "90", "--max-filesize", "1500000",
                           "-H", "Accept: application/vnd.github.raw+json", API + name + "?ref=" + REVISION],
                          stdout=subprocess.PIPE) as proc:
        try:
            yield proc.stdout
        finally:
            proc.stdout.close()
        if proc.wait():
            raise RuntimeError("Sample request failed")


@contextmanager
def decoded(raw):
    if sys.version_info >= (3, 14):
        from compression import zstd
        with zstd.open(raw, "rb") as stream:
            yield stream
    else:
        with subprocess.Popen(["zstd", "-dc"], stdin=raw, stdout=subprocess.PIPE) as proc:
            try:
                yield proc.stdout
            finally:
                proc.stdout.close()
            if proc.wait():
                raise ValueError("Invalid zstd input")


def records(root, name):
    if not name:
        return
    with source(root, name) as raw, decoded(raw) as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def games_index(stream, ids):
    eligible = defaultdict(set)
    for g in csv.DictReader(stream):
        if (g["title"] == "val" and g["series_id"] in ids and
                g["session_valid"].lower() == "true" and g["finished"].lower() == "true"):
            eligible[g["series_id"]].add((int(g["session"]), g["game_id"]))
    return eligible


def build(root, selected, mode):
    with source(root, "meta/games.csv") as raw:
        valid = games_index(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""),
                            {r["series_id"] for r in selected})
    cube, audit = Cube(), Counter()
    for row in selected:
        sid = row["series_id"]
        audit["indexed"] += 1
        if not valid[sid]:
            audit["no_valid_games"] += 1
            continue
        if not row["ability_supplement"]:
            audit["no_supplement"] += 1
        feed = records(root, row["file"])
        supplement = records(root, row["ability_supplement"])
        for item in stream_series(feed, supplement, sid, valid[sid], audit):
            cube.add(item)
        if audit["indexed"] % 25 == 0:
            print("Processed", audit["indexed"], "series", file=sys.stderr, flush=True)
    rows = cube.export()
    if not rows:
        raise ValueError("No complete eligible rounds. Existing output preserved")
    # Generate a reproducible first review and a cross-check for the browser.
    home = "79" if "79" in cube.teams else None
    options = {(r["team"], r["map"]) for r in rows if r["team"] != home}
    if not options:
        raise ValueError("No opponents in sample")
    def priority(pair):
        p = summarize(rows, *pair)
        return bool(p["op"]), p["n"], p["op"], pair
    team, map_name = max(options, key=priority)
    return dict(version=1, mode=mode, audit=audit, size=SIZE, small=SMALL, teams=cube.teams,
                home=home, initial=dict(team=team, map=map_name,
                                       card=anti_strat(summarize(rows, team, map_name))), rows=rows)


def write_result(data, path=OUTPUT):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as out:
        temp = Path(out.name)
        try:
            json.dump(data, out, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            out.write("\n")
            out.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--sample", action="store_true", help="Stream two fixed public examples")
    modes.add_argument("--cloud", action="store_true", help="Read a full GCP-local index")
    parser.add_argument("--data-dir", type=Path, default=os.environ.get("STL_DATA_DIR"))
    parser.add_argument("--expect-series", type=int)
    args = parser.parse_args()
    if args.sample:
        root = None
        selected = [dict(series_id=s, file=f"val/events_{s}_grid.jsonl.zst",
                         ability_supplement=f"val-ability-supplements/{s}.jsonl.zst") for s in SAMPLE]
        mode = "sample"
    else:
        root = (args.data_dir or ROOT.parent / "stl-hackathon-2026-grid-starter").resolve()
        selected = plan(root, args.cloud)
        mode = "cloud" if args.cloud else "subset"
    if args.expect_series is not None and len(selected) != args.expect_series:
        parser.error("Unexpected series count")
    data = build(root, selected, mode)
    write_result(data)
    print(json.dumps(data["audit"]), OUTPUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
